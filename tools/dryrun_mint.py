#!/usr/bin/env python3
"""干跑验证：构造一对 commit+reveal，不广播"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 用链上已有的 commit 输出来模拟 reveal（验证签名逻辑）
# commit txid: 7e22bb03b6ebf0795f872eb445b3c80a32debafd614add01be9aaada846da7fc
# commit vout: 0, value: 1666 sats
# 已知 reveal tx: 36b272e102d83d23b7206c5cf62b58d81e7cda34fbf88adfd64cedcc5b5205bf（链上已存在）

import os; from dotenv import load_dotenv
from bitcoinutils.setup import setup
from bitcoinutils.keys import PrivateKey, PublicKey
from bitcoinutils.transactions import Transaction, TxInput, TxOutput, TxWitnessInput
from bitcoinutils.utils import tagged_hash
from bitcoinutils.script import Script
import secrets

ENV_FILE = r"D:\project\.env\tacit_wallet2.env"
setup('mainnet')
load_dotenv(ENV_FILE)
priv_hex = os.environ.get('TACIT_PRIV_HEX', '')
priv = PrivateKey(secret_exponent=int(priv_hex, 16))
pub  = priv.get_public_key()
addr_p2wpkh = pub.get_segwit_address()
addr_p2pkh  = pub.get_address()
xonly = pub.to_hex()[2:]

NUMS_KEY   = '50929b74c1a04954b78b4b6035e97a5e078a5a0f28ec96d547bfee9ace803ac0'
ASSET_ID   = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'
ETCH_TXID  = 'c2542e7fbaa8c0c9fa632d8720ebf0ba602f9cda8a4c4b1e5ca5d9e41acc4067'
COMMIT_VAL = 1666
TOKEN_VAL  = 546
nums_pub   = PublicKey('02' + NUMS_KEY)

def build_script():
    payload = (bytes([0x28]) + bytes.fromhex(ASSET_ID) + bytes.fromhex(ETCH_TXID) +
               bytes([0x02]) + secrets.token_bytes(32) +
               (100).to_bytes(8, 'little') + secrets.token_bytes(32))
    return (bytes([0x20]) + bytes.fromhex(xonly) +
            bytes([0xac, 0x00, 0x63, 0x05]) + b'TACIT' +
            bytes([0x01, 0x01, 0x4c, 0x8a]) + payload +
            bytes([0x68]))

# ── 构造 commit ──────────────────────────────────────
# 用 split UTXO 之一（未确认，模拟）
SIM_UTXO_TXID = '0e42d7248f60bbbaf7c1a6cd8b3e868c7ea8df132c4d25d5f1f92cef81efb8a8'
SIM_UTXO_VOUT = 0
SIM_UTXO_VAL  = 8578

tacit_script = build_script()
assert len(tacit_script) == 185
tapleaf_data = bytes([0xc0, len(tacit_script)]) + tacit_script
tapleaf_hash = tagged_hash(tapleaf_data, 'TapLeaf')
p2tr_addr = nums_pub.get_taproot_address(scripts=tapleaf_hash)
print(f'[*] script len: {len(tacit_script)}B')
print(f'[*] P2TR commit addr: {p2tr_addr.to_string()}')

# commit tx
fee_commit = 3 * (4+1+41+1+43+31+4 + (2+109)//4 + 1)  # ~approx
change = SIM_UTXO_VAL - COMMIT_VAL - fee_commit
txin_c = TxInput(SIM_UTXO_TXID, SIM_UTXO_VOUT)
outs_c = [
    TxOutput(COMMIT_VAL, p2tr_addr.to_script_pub_key()),
    TxOutput(change, addr_p2wpkh.to_script_pub_key()),
]
tx_commit = Transaction([txin_c], outs_c, has_segwit=True)
sig_c = priv.sign_segwit_input(tx_commit, 0, addr_p2pkh.to_script_pub_key(), SIM_UTXO_VAL)
tx_commit.set_witness(0, TxWitnessInput([sig_c, pub.to_hex()]))
raw_commit = tx_commit.serialize()
print(f'[*] commit raw: {len(raw_commit)//2}B  hex[:40]: {raw_commit[:40]}')

# 计算 commit txid（for reveal input）
import hashlib
raw_bytes = bytes.fromhex(raw_commit)
commit_txid = hashlib.sha256(hashlib.sha256(raw_bytes).digest()).digest()[::-1].hex()
print(f'[*] commit txid (simulated): {commit_txid[:20]}...')

# ── 构造 reveal ──────────────────────────────────────
txin_r = TxInput(commit_txid, 0)
outs_r = [TxOutput(TOKEN_VAL, addr_p2wpkh.to_script_pub_key())]
tx_reveal = Transaction([txin_r], outs_r, has_segwit=True)

tapleaf_script_obj = Script.from_raw(tacit_script.hex())
sig_r = priv.sign_taproot_input(
    tx_reveal, 0,
    utxo_scripts=[p2tr_addr.to_script_pub_key()],
    amounts=[COMMIT_VAL],
    script_path=True,
    tapleaf_script=tapleaf_script_obj,
    tapleaf_scripts=tapleaf_hash,
    tweak=False,
)
parity = 0x01 if p2tr_addr.is_odd else 0x00
ctrl = bytes([0xc0 | parity]) + bytes.fromhex(NUMS_KEY)
tx_reveal.set_witness(0, TxWitnessInput([sig_r, tacit_script.hex(), ctrl.hex()]))
raw_reveal = tx_reveal.serialize()
print(f'[*] reveal raw: {len(raw_reveal)//2}B  hex[:40]: {raw_reveal[:40]}')
print(f'[*] sig length: {len(sig_r)//2}B (expect 64)')
print(f'[*] ctrl[0]: {hex(ctrl[0])} (parity={parity})')
print()
print('[+] 干跑成功，commit + reveal 均构造完成，未广播')
print(f'[*] 每笔 mint 总成本: ~{COMMIT_VAL + fee_commit} sats (commit fee {fee_commit} + reveal fee {COMMIT_VAL-TOKEN_VAL})')
