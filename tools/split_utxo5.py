#!/usr/bin/env python3
"""
分拆 wallet4 最大 UTXO 为 12 个等额 UTXO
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

ENV_FILE = r"D:\project\.env\tacit_wallet5.env"
ADDR     = 'bc1qm3ekqxqyvl2rfcucg5mw0aun6lc535ttxukcvg'
N_OUT    = 12
FEE_RATE = 4.6   # sat/vB
proxies  = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

DRY_RUN = False  # 已确认，将广播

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
print("[*] 钱包4 私钥/地址校验通过")

# ── 获取最大已确认 UTXO ──
r = requests.get(f'https://blockstream.info/api/address/{ADDR}/utxo',
                 proxies=proxies, verify=False, timeout=15)
utxos = [u for u in r.json() if u.get('status', {}).get('confirmed') and u['value'] > 546]
if not utxos:
    print("[X] 无可用已确认 UTXO（>546 sats）"); sys.exit(1)

utxos.sort(key=lambda u: u['value'], reverse=True)
best = utxos[0]
INPUT_TXID = best['txid']
INPUT_VOUT = best['vout']
INPUT_VAL  = best['value']
print(f"[*] 选用 UTXO: {INPUT_TXID[:20]}... vout={INPUT_VOUT} val={INPUT_VAL} sats")
print(f"[*] 共 {len(utxos)} 个可用 UTXO")

# ── 估算 vsize（1 P2WPKH in, N_OUT P2WPKH out）──
base    = 4 + 1 + 41 + 1 + 31 * N_OUT + 4
witness = 2 + 109
vsize   = (base * 3 + (base + witness)) // 4 + 1
fee     = int(vsize * FEE_RATE) + 1
each    = (INPUT_VAL - fee) // N_OUT
remainder = INPUT_VAL - fee - each * N_OUT

print(f"\n[*] vsize ~{vsize} vB | fee {fee} sats | 每个输出 {each} sats | 尾差 {remainder} sats")
print(f"[*] 总输入 {INPUT_VAL} sats → {N_OUT} × {each} sats + 尾差 {remainder} sats → 费用 {fee} sats")

if each < 546:
    print(f"[X] 每个输出 {each} sats < dust 546 sats，中止"); sys.exit(1)

# ── 构造交易 ──
txin = TxInput(INPUT_TXID, INPUT_VOUT)
outs = []
for i in range(N_OUT):
    val = each + (remainder if i == N_OUT - 1 else 0)
    outs.append(TxOutput(val, addr.to_script_pub_key()))

tx = Transaction([txin], outs, has_segwit=True)

script_code = addr_p2pkh.to_script_pub_key()
sig = priv.sign_segwit_input(tx, 0, script_code, INPUT_VAL)
tx.set_witness(0, TxWitnessInput([sig, pub.to_hex()]))

raw = tx.serialize()
print(f"[*] 实际序列化大小 {len(raw)//2} bytes")

if DRY_RUN:
    print(f"\n[DRY RUN] 未广播。确认后把 DRY_RUN 改为 False 重新运行。")
else:
    print("\n[*] 广播中...")
    for url in ['https://blockstream.info/api/tx', 'https://mempool.space/api/tx']:
        try:
            resp = requests.post(url, data=raw, proxies=proxies, verify=False, timeout=20)
            if resp.status_code == 200:
                print(f"[+] 成功! txid: {resp.text.strip()}"); break
            else:
                print(f"[!] {url} 失败 {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            print(f"[!] {url} error: {e}")
