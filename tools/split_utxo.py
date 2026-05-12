#!/usr/bin/env python3
"""
分拆 wallet2 主余额为 10 个等额 UTXO
只花 86953 sats 那笔，546 sats token UTXO 一律不动
"""
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests, urllib3
urllib3.disable_warnings()
from dotenv import load_dotenv
from bitcoinutils.setup import setup
from bitcoinutils.transactions import Transaction, TxInput, TxOutput, TxWitnessInput
from bitcoinutils.keys import PrivateKey

ENV_FILE   = r"D:\project\.env\tacit_wallet2.env"
ADDR       = 'bc1qg2mf7gsp4ewnpydv8aw0wss8qxavllje6pfue8'
INPUT_TXID = '9956e18b687141bce2b38e6d612fda1224f1b14e2b74e9ed516bc02c28c06849'
INPUT_VOUT = 1
INPUT_VAL  = 86953  # sats
N_OUT      = 10
FEE_RATE   = 3      # sat/vB
proxies    = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

# ── 加载私钥 ──
load_dotenv(ENV_FILE)
priv_hex = os.environ.get("TACIT_PRIV_HEX", "")
if not priv_hex:
    print("[X] TACIT_PRIV_HEX 未找到"); sys.exit(1)

setup('mainnet')
priv     = PrivateKey(secret_exponent=int(priv_hex, 16))
pub      = priv.get_public_key()
addr     = pub.get_segwit_address()      # P2WPKH，用于输出 scriptPubKey
addr_p2pkh = pub.get_address()           # P2PKH，BIP143 签名用 scriptCode
assert addr.to_string() == ADDR, f"地址不符: {addr.to_string()}"
print("[*] 私钥/地址校验通过")

# ── 估算 vsize（1 P2WPKH in, N_OUT P2WPKH out）──
# base: 4+1+41+1+31*N+4  witness: 2+109
base    = 4 + 1 + 41 + 1 + 31 * N_OUT + 4
witness = 2 + 109  # marker+flag + (2 items: sig+pubkey)
vsize   = (base * 3 + (base + witness)) // 4 + 1  # ceil
fee     = vsize * FEE_RATE
each    = (INPUT_VAL - fee) // N_OUT
remainder = INPUT_VAL - fee - each * N_OUT

print(f"[*] vsize ~{vsize} vB | fee {fee} sats | 每个输出 {each} sats | 尾差 {remainder} sats")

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
print(f"[*] 实际原始大小 {actual_size} bytes")
print(f"[*] raw hex: {raw[:80]}...")

# ── 广播 ──
print("\n[*] 广播中...")
resp = requests.post(
    'https://blockstream.info/api/tx',
    data=raw, proxies=proxies, verify=False, timeout=20
)
if resp.status_code == 200:
    print(f"[+] 成功! txid: {resp.text.strip()}")
else:
    print(f"[X] 失败 {resp.status_code}: {resp.text[:200]}")
