# Tacit Finance FAIR Mint — 交接文档

生成时间: 2026-05-10

---

## 一、项目概述

在 Bitcoin 主网上，用 Python 直接构造交易，对 tacit.finance 的 FAIR 代币进行链式 Mint（commit+reveal 两笔交易，多笔串联节省 gas）。

---

## 二、钱包信息

| 钱包 | 地址 | 私钥文件 |
|------|------|---------|
| 钱包3 | `bc1q3mmj3ssgm4dfwen2uyylhmgknfjvvpue2pnjrt` | `D:\project\.env\tacit_wallet3.env` (变量名: `TACIT_PRIV_HEX`) |
| 钱包2 | `bc1qg2mf7gsp4ewnpydv8aw0wss8qxavllje6pfue8` | `D:\project\.env\tacit_wallet2.env` |

**注意**：私钥绝对不能打印到控制台或出现在聊天里。

---

## 三、FAIR 代币信息

| 字段 | 值 |
|------|----|
| Asset ID | `c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83` |
| Etch TXID | `c2542e7fbaa8c0c9fa632d8720ebf0ba602f9cda8a4c4b1e5ca5d9e41acc4067` |
| Etch 区块 | 948488 |
| Cap | 21,000,000 FAIR |
| 每笔 mint | 100 FAIR |
| Ticker | FAIR |
| Decimals | 0 |
| 开始高度 | 948489（etch+1） |
| 结束高度 | 无限制 |

---

## 四、主要脚本

### `D:\project\chain_mint_w3.py` ← 核心脚本

链式 Mint 脚本（钱包3）。当前配置：
- `MINT_COUNT = 2`
- `FEE_RATE = 6.8` sat/vB
- `DRY_RUN = False`（已设为广播模式）
- `COMMIT_VAL = 1666` sats（commit 输出）
- `TOKEN_VAL = 546` sats（token UTXO）

**改几笔就改 `MINT_COUNT`，改费率改 `FEE_RATE`。**

---

## 五、协议核心：T_PMINT Payload 格式（§5.9）

```
payload (138 bytes):
  [0]      op         : 0x28
  [1:33]   asset_id   : 32 bytes
  [33:65]  etch_txid  : 32 bytes（display/BE 格式）
  [65:98]  commitment : 33 bytes（Pedersen 压缩点，见下）
  [98:106] amount     : 8 bytes u64 LE（= 100）
  [106:138] blinding  : 32 bytes（Pedersen scalar，大端序）
```

Reveal script 完整结构（185 bytes）：
```
bytes([0x20]) + xonly_pubkey(32)           # push32 pubkey
bytes([0xac, 0x00, 0x63, 0x05]) + b'TACIT' # CHECKSIG+OP_0+OP_IF+push5
bytes([0x01, 0x01, 0x4c, 0x8a]) + payload  # ver=1 + PUSHDATA1(138) + payload
bytes([0x68])                               # OP_ENDIF
```

Witness 结构：
```
witness[0] = schnorr_sig (64B)
witness[1] = envelope_script (185B)
witness[2] = control_block (33B) = (0xc0 | parity) + NUMS_KEY
```

---

## 六、Pedersen 承诺（最重要的修复）

**所有历史 mint 失败的根本原因**：payload 里 commitment 和 blinding 必须满足数学方程：
```
C = amount · H + blinding · G
```
之前用随机 nonce 填充，validator §5.9 规则6+7 验证失败，报错 `Inflation attempt detected`。

### H 的推导（NUMS 生成点）

```python
import hashlib
from ecdsa import SECP256k1
from ecdsa.ellipticcurve import INFINITY, Point as EcPoint

CURVE = SECP256k1.curve; G = SECP256k1.generator
ORDER = SECP256k1.order; P_MOD = CURVE.p()

def derive_H():
    seed = hashlib.sha256(b"tacit-generator-H-v1").digest()
    for ctr in range(256):
        x = int.from_bytes(hashlib.sha256(seed + bytes([ctr])).digest(), 'big')
        if x == 0 or x >= P_MOD: continue
        y2 = (pow(x, 3, P_MOD) + 7) % P_MOD
        if pow(y2, (P_MOD - 1) // 2, P_MOD) != 1: continue
        y = pow(y2, (P_MOD + 1) // 4, P_MOD)
        if y % 2 != 0: y = P_MOD - y  # 取偶数 y（0x02 前缀）
        H = EcPoint(CURVE, x, y)
        if H != INFINITY: return H
```

实际 counter=1，H.x = `bd7bf40f...`

### 正确的承诺计算

```python
import secrets

def pedersen_commit(amount: int, blinding: int) -> bytes:
    H = derive_H()
    C = H * (amount % ORDER) + G * (blinding % ORDER)
    x, y = C.x(), C.y()
    return bytes([0x02 if y % 2 == 0 else 0x03]) + x.to_bytes(32, 'big')

# 生成随机 blinding（必须在 (0, ORDER) 内）
blinding    = secrets.randbelow(ORDER - 1) + 1
commitment  = pedersen_commit(100, blinding)   # 33 bytes
blinding_be = blinding.to_bytes(32, 'big')     # 大端序
```

---

## 七、其他关键参数

| 参数 | 值 | 说明 |
|------|----|------|
| NUMS_KEY | `50929b74c1a04954b78b4b6035e97a5e078a5a0f28ec96d547bfee9ace803ac0` | P2TR 内部密钥（无私钥） |
| asset_id 计算 | `SHA256(etch_txid_internal + vout_LE)` | etch_txid_internal = bytes.fromhex(ETCH_TXID)[::-1] |
| etch_txid in payload | display/BE 格式（不反转） | 已验证与链上 credited mint 一致 |
| parity | `p2tr_addr.is_odd()` — 注意**必须带括号** | 之前 bug：`is_odd` 无括号返回方法对象，永远为 True |
| 链式 txid | 广播 commit 后用 API 返回的真实 txid 构建 reveal | 之前 bug：用本地 wtxid（≠ txid）导致 `bad-txns-inputs-missingorspent` |
| 费率计算 | `int(vsize * FEE_RATE) + 1` | 必须 int()，否则 float 传给 TxOutput 报错 |
| 干跑占位 txid | `local_wtxid(raw_commit)` | 不能用全零，会导致 IndexError |
| 确认深度 | ≥ 3 才计入 FAIR 余额 | "pending 1/3" 是正常的，约 30 分钟 |

---

## 八、当前状态（2026-05-10）

### 历史 mint（全部失败，原因：Pedersen 承诺无效）
- 钱包3 历史链式 mint：9 笔，blocks 948637-948641，全部 `Inflation attempt detected`
- 已丢失约 9×(1120+commit_fee) sats 的 gas

### 手动 mint（已计入）
- 钱包3 手动3笔：block 948633，全部 credited（用 tacit.finance UI）

### 最新广播（2026-05-10，使用修复后代码）
| # | commit txid | reveal txid | 状态 |
|---|------------|------------|------|
| Mint1 | `f7c125fafb4403222023c5e1e1e09012d6d4f8f93b3c0e9fb5e6255658c80502` | `8e79d5a7ee510f18ccb613c4ed6a6b846c2240c6e269224cad5b67432ceaf7ba` | 待确认 |
| Mint2 | `9217c1b49520946a106a121bc73cce75ff20d864f42312e07605c4459f0a083d` | `accfccb0a49fdba8f4e91bcf1d8886ad4953e255088e4198d62b568edd710401` | 待确认 |

费率：6.8 sat/vB，总成本约 5,414 sats

---

## 九、钱包3 当前 UTXO 情况

- 分割交易产生了 10 个 UTXO（`split_utxo3.py`，txid: `2be0bbb2...`）
- 每个约 29,747 sats（已用2个做链式mint，找零约 21,718 sats）
- FAIR token UTXO（546 sats）不要动，已在保护逻辑里排除（`u['value'] > 546`）

---

## 十、环境

- Python: 3.13，`D:\project\.venv`
- 关键包：`bitcoin-utils`，`python-dotenv`，`requests`，`ecdsa`
- 代理：`http://127.0.0.1:7897`（所有 requests 调用都需带 proxies）
- blockstream.info（广播）+ mempool.space（查询）

---

## 十一、下次继续 mint 的步骤

1. 修改 `chain_mint_w3.py`：
   - `MINT_COUNT = N`（想 mint 几笔）
   - `FEE_RATE = X.X`（当前建议 ≥ 5 sat/vB）
   - `DRY_RUN = False`
2. 运行：`.venv\Scripts\python chain_mint_w3.py`
3. 等 3 个区块（~30 分钟）后去 tacit.finance 确认余额

---

## 十二、§5.9 验证规则（完整）

1. `asset_id == SHA256(etch_txid_internal || vout_0_LE)` ✅
2. etch_txid 指向的交易必须是 T_PETCH（op=0x27） ✅
3. `amount == petch.mint_limit`（= 100） ✅
4. 确认区块在 `[948489, ∞)` 内 ✅
5. `prior_count × 100 + 100 ≤ 21,000,000`（cap 未满） ✅
6. `0 < blinding < curve_order` ✅（现在用 `secrets.randbelow(ORDER-1)+1`）
7. `pedersenCommit(100, blinding) == commitment` ✅（现在正确计算）
