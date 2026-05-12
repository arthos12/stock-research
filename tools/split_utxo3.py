#!/usr/bin/env python3
"""
分拆 wallet3 主余额（300,000 sats）为 10 个等额 UTXO
执行前必须得到用户明确同意。
"""
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests, urllib3
urllib3.disable_warnings()
from dotenv import load_dotenv
from bitcoinutils.setup import setup
from bitcoinutils.transactions import Transaction, TxInput, TxOutput, TxWitnessInput
from bitcoinutils.keys import PrivateKey

ENV_FILE   = r"D:\project\.env\tacit_wallet3.env"
ADDR       = 'bc1q3mmj3ssgm4dfwen2uyylhmgknfjvvpue2pnjrt'
INPUT_TXID = '8804ff4130b9f369903d3cc36c719c37baef6221bcb04f080f57da2f5d0695c3'
INPUT_VOUT = 0
INPUT_VAL  = 300000  # sats
N_OUT      = 10
FEE_RATE   = 6.5     # sat/vB
proxies    = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

DRY_RUN = False

# ── 加载私钥 ──
load_dotenv(ENV_FILE)
priv_hex = os.environ.get("TACIT_PRIV_HEX", "")
if not priv_hex:
    print("[X] TACIT_PRIV_HEX 未找到"); sys.exit(1)

setup('mainnet')
priv       = PrivateKey(secret_exponent=int(priv_hex, 16))
pub        = priv.get_public_key()
addr       = pub.get_segwit_address()
addr_p2pkh = pub.get_address()
assert addr.to_string() == ADDR, f"地址不符: {addr.to_string()}"
print("[*] 私钥/地址校验通过")

# ── 估算 vsize（1 P2WPKH in, N_OUT P2WPKH out）──
base    = 4 + 1 + 41 + 1 + 31 * N_OUT + 4
witness = 2 + 109
vsize   = (base * 3 + (base + witness)) // 4 + 1
fee     = int(vsize * FEE_RATE) + 1  # 向上取整保证费率达标
each    = (INPUT_VAL - fee) // N_OUT
remainder = INPUT_VAL - fee - each * N_OUT

print(f"[*] vsize ~{vsize} vB | fee {fee} sats | 每个输出 {each} sats | 尾差 {remainder} sats")
print(f"[*] 总输入 {INPUT_VAL} sats → 10 × {each} sats + 尾差 {remainder} sats → 费用 {fee} sats")

# ── 构造交易 ──
txin = TxInput(INPUT_TXID, INPUT_VOUT)
outs = []
for i in range(N_OUT):
    val = each + (remainder if i == N_OUT - 1 else 0)
    outs.append(TxOutput(val, addr.to_script_pub_key()))

tx = Transaction([txin], outs, has_segwit=True)

# ── 签名（BIP143：scriptCode 用 P2PKH 格式）──
script_code = addr_p2pkh.to_script_pub_key()
sig = priv.sign_segwit_input(tx, 0, script_code, INPUT_VAL)
tx.set_witness(0, TxWitnessInput([sig, pub.to_hex()]))

raw = tx.serialize()
actual_size = len(raw) // 2
print(f"[*] 实际序列化大小 {actual_size} bytes")

if DRY_RUN:
    print(f"\n[DRY RUN] 未广播。确认后把 DRY_RUN 改为 False 重新运行。")
    print(f"[DRY RUN] raw hex (前80字符): {raw[:80]}...")
else:
    print("\n[*] 广播中...")
    resp = requests.post(
        'https://blockstream.info/api/tx',
        data=raw, proxies=proxies, verify=False, timeout=20
    )
    if resp.status_code == 200:
        print(f"[+] 成功! txid: {resp.text.strip()}")
    else:
        print(f"[X] 失败 {resp.status_code}: {resp.text[:200]}")
