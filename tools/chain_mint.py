#!/usr/bin/env python3
"""
tacit.finance FAIR 链式 Mint
直接构造 Bitcoin 交易，不经过 UI
流程: commit_1 -> reveal_1 -> commit_2 -> reveal_2 -> ...
每对 commit/reveal 用上一笔的找零 UTXO 作为输入（链式）

执行前必须得到用户明确同意。
"""
import sys, io, os, secrets
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests, urllib3
urllib3.disable_warnings()
from dotenv import load_dotenv
from bitcoinutils.setup import setup
from bitcoinutils.keys import PrivateKey, PublicKey
from bitcoinutils.transactions import Transaction, TxInput, TxOutput, TxWitnessInput
from bitcoinutils.utils import tagged_hash
from bitcoinutils.script import Script

# ── 配置 ──────────────────────────────────────────────
ENV_FILE   = r"D:\project\.env\tacit_wallet2.env"
WALLET_ADDR = 'bc1qg2mf7gsp4ewnpydv8aw0wss8qxavllje6pfue8'

ASSET_ID   = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'
ETCH_TXID  = 'c2542e7fbaa8c0c9fa632d8720ebf0ba602f9cda8a4c4b1e5ca5d9e41acc4067'
MINT_AMOUNT = 100  # FAIR per mint

NUMS_KEY   = '50929b74c1a04954b78b4b6035e97a5e078a5a0f28ec96d547bfee9ace803ac0'
COMMIT_VAL = 1666  # sats for commit output (covers reveal fee)
TOKEN_VAL  = 546   # sats for token UTXO output
FEE_RATE   = 3     # sat/vB

proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

MINT_COUNT = 5  # 默认，main() 里会让用户确认

# ── 加载密钥 ────────────────────────────────────────
setup('mainnet')
load_dotenv(ENV_FILE)
priv_hex = os.environ.get('TACIT_PRIV_HEX', '')
if not priv_hex:
    print('[X] TACIT_PRIV_HEX 未找到'); sys.exit(1)

priv = PrivateKey(secret_exponent=int(priv_hex, 16))
pub  = priv.get_public_key()
addr_p2wpkh  = pub.get_segwit_address()   # 找零/token 地址
addr_p2pkh   = pub.get_address()          # BIP143 scriptCode
xonly_pubkey = pub.to_hex()[2:]           # 32B x-only

assert addr_p2wpkh.to_string() == WALLET_ADDR
print('[*] 私钥/地址校验通过, x-only:', xonly_pubkey[:16] + '...')

nums_pub = PublicKey('02' + NUMS_KEY)

# ── 工具函数 ─────────────────────────────────────────

def build_tacit_script(xonly_hex: str) -> bytes:
    """构造 185B TACIT reveal script（带随机 nonce）"""
    xonly = bytes.fromhex(xonly_hex)
    asset = bytes.fromhex(ASSET_ID)
    etch  = bytes.fromhex(ETCH_TXID)
    nonce1 = secrets.token_bytes(32)
    nonce2 = secrets.token_bytes(32)
    amount_le = MINT_AMOUNT.to_bytes(8, 'little')  # 100 = 0x6400000000000000

    payload = bytes([0x28]) + asset + etch + bytes([0x03]) + nonce1 + amount_le + nonce2
    assert len(payload) == 138, f'payload len {len(payload)}'

    script = (
        bytes([0x20]) + xonly +     # push32 pubkey
        bytes([0xac]) +             # OP_CHECKSIG
        bytes([0x00]) +             # OP_FALSE
        bytes([0x63]) +             # OP_IF
        bytes([0x05]) + b'TACIT' + # push5 "TACIT"
        bytes([0x01, 0x01]) +       # push1 version=1
        bytes([0x4c, 0x8a]) + payload +  # PUSHDATA1 138 <payload>
        bytes([0x68])               # OP_ENDIF
    )
    assert len(script) == 185, f'script len {len(script)}'
    return script


def script_to_p2tr(tacit_script: bytes):
    """用 NUMS 内部密钥 + TACIT script 派生 P2TR 地址"""
    tapleaf_data = bytes([0xc0]) + bytes([len(tacit_script)]) + tacit_script
    tapleaf_hash = tagged_hash(tapleaf_data, 'TapLeaf')
    p2tr_addr = nums_pub.get_taproot_address(scripts=tapleaf_hash)
    return p2tr_addr, tapleaf_hash


def estimate_commit_vsize(n_inputs=1):
    # P2WPKH inputs + 2 outputs (P2TR + P2WPKH)
    base = 4 + 1 + n_inputs * 41 + 1 + 43 + 31 + 4  # P2TR out=43B
    wit  = 2 + n_inputs * 109
    return (base * 3 + (base + wit)) // 4 + 1


def estimate_reveal_vsize():
    # 1 P2TR script-path input (sig=64, script=185, ctrl=33) + 1 P2WPKH output
    # witness: 1(count) + 1+64(sig) + 1+185(script) + 1+33(ctrl) = 286 bytes
    base = 4 + 1 + 41 + 1 + 31 + 4   # input scriptSig=0
    wit  = 2 + 286
    return (base * 3 + (base + wit)) // 4 + 1


def broadcast(raw_hex: str) -> str:
    resp = requests.post(
        'https://blockstream.info/api/tx',
        data=raw_hex, proxies=proxies, verify=False, timeout=20
    )
    if resp.status_code == 200:
        return resp.text.strip()
    raise RuntimeError(f'broadcast failed {resp.status_code}: {resp.text[:200]}')


def build_commit_tx(input_txid: str, input_vout: int, input_val: int,
                    tacit_script: bytes, p2tr_addr):
    """构造 commit 交易（P2WPKH → P2TR + 找零）"""
    fee = estimate_commit_vsize() * FEE_RATE
    change = input_val - COMMIT_VAL - fee
    assert change > 546, f'找零 {change} 太少'

    txin = TxInput(input_txid, input_vout)
    outs = [
        TxOutput(COMMIT_VAL, p2tr_addr.to_script_pub_key()),
        TxOutput(change, addr_p2wpkh.to_script_pub_key()),
    ]
    tx = Transaction([txin], outs, has_segwit=True)
    sig = priv.sign_segwit_input(tx, 0, addr_p2pkh.to_script_pub_key(), input_val)
    tx.set_witness(0, TxWitnessInput([sig, pub.to_hex()]))
    return tx


def build_reveal_tx(commit_txid: str, commit_vout: int,
                    tacit_script: bytes, p2tr_addr, tapleaf_hash: bytes):
    """构造 reveal 交易（P2TR script-path → token UTXO）"""
    fee = COMMIT_VAL - TOKEN_VAL  # 1666 - 546 = 1120 sats
    assert fee > 0

    txin = TxInput(commit_txid, commit_vout)
    outs = [TxOutput(TOKEN_VAL, addr_p2wpkh.to_script_pub_key())]
    tx = Transaction([txin], outs, has_segwit=True)

    # Tapscript script-path 签名（不 tweak 私钥）
    p2tr_script_pubkey = p2tr_addr.to_script_pub_key()
    tapleaf_script_obj = Script.from_raw(tacit_script.hex())
    sig = priv.sign_taproot_input(
        tx, 0,
        utxo_scripts=[p2tr_script_pubkey],
        amounts=[COMMIT_VAL],
        script_path=True,
        tapleaf_script=tapleaf_script_obj,
        tapleaf_scripts=tapleaf_hash,
        tweak=False,
    )
    # 控制块 parity：output key 奇偶影响第一字节
    parity = 0x01 if p2tr_addr.is_odd() else 0x00
    control_block = bytes([0xc0 | parity]) + bytes.fromhex(NUMS_KEY)
    tx.set_witness(0, TxWitnessInput([
        sig,
        tacit_script.hex(),
        control_block.hex(),
    ]))
    return tx


# ── 主流程 ──────────────────────────────────────────
def main():
    # 查当前可用 UTXO（排除 546 sats token UTXO）
    r = requests.get(
        'https://blockstream.info/api/address/' + WALLET_ADDR + '/utxo',
        proxies=proxies, verify=False, timeout=15
    )
    utxos = [u for u in r.json() if u['value'] > 546 and u.get('status', {}).get('confirmed')]
    if not utxos:
        print('[X] 没有可用已确认 UTXO（>546 sats）')
        sys.exit(1)

    print(f'[*] 可用 UTXO: {len(utxos)} 个')
    for u in utxos:
        print(f'    {u["txid"][:20]}... vout={u["vout"]} value={u["value"]} sats')

    # ── 计算成本 ──
    commit_fee = estimate_commit_vsize() * FEE_RATE
    reveal_fee = COMMIT_VAL - TOKEN_VAL
    total_per_mint = COMMIT_VAL + commit_fee  # 从 UTXO 扣除的 sats
    print(f'\n[*] 每笔 mint 成本估算:')
    print(f'    commit fee: ~{commit_fee} sats | reveal fee: {reveal_fee} sats')
    print(f'    总花费/mint: ~{total_per_mint} sats')
    print(f'    计划 mint: {MINT_COUNT} 次 = {MINT_COUNT * 100} FAIR')
    print(f'    总花费: ~{MINT_COUNT * total_per_mint} sats')

    # ── 必须等用户确认 ──
    print('\n[!] 以上是干跑计划，尚未广播任何交易。')
    print('[!] 请在聊天里告诉我"确认执行"后才会广播。')
    return utxos


if __name__ == '__main__':
    utxos = main()
