#!/usr/bin/env python3
"""
从备份文件里取出 tacit_script，重新构造并广播 reveal_3
commit_3 已确认，P2TR UTXO 是真实可花费的
"""
import sys, io, os, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()

from dotenv import load_dotenv
from bitcoinutils.setup import setup
from bitcoinutils.keys import PrivateKey, PublicKey
from bitcoinutils.transactions import Transaction, TxInput, TxOutput, TxWitnessInput
from bitcoinutils.utils import tagged_hash
from bitcoinutils.script import Script

ENV_FILE     = r"D:\project\.env\tacit_wallet3.env"
WALLET_ADDR  = 'bc1q3mmj3ssgm4dfwen2uyylhmgknfjvvpue2pnjrt'
NUMS_KEY     = '50929b74c1a04954b78b4b6035e97a5e078a5a0f28ec96d547bfee9ace803ac0'
COMMIT_TXID  = '7daf4bdd68a9896739744d1b89067a662d4a3aed012396baf0652e875812fbea'
COMMIT_VAL   = 1666
TOKEN_VAL    = 546
proxies      = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

setup('mainnet')
load_dotenv(ENV_FILE)
priv_hex = os.environ.get('TACIT_PRIV_HEX', '')
priv = PrivateKey(secret_exponent=int(priv_hex, 16))
pub  = priv.get_public_key()
addr_p2wpkh = pub.get_segwit_address()
assert addr_p2wpkh.to_string() == WALLET_ADDR
print(f'[*] 私钥/地址校验通过')

# ── 从备份 reveal 提取 tacit_script ──────────────────
lines = open(r'D:\project\reveal_backup_mint3.hex').read().strip().split('\n')
raw_backup  = lines[1].split('=', 1)[1]

# 手动解析 segwit witness 提取 script bytes
b = bytes.fromhex(raw_backup)
pos = 6  # 跳过 version(4) + marker(1) + flag(1)
pos += 1 + 41  # vin_count + 1 input(41B)
vout_count = b[pos]; pos += 1
for _ in range(vout_count):
    val = b[pos:pos+8]; pos += 8
    sc_len = b[pos]; pos += 1
    pos += sc_len
stack_count = b[pos]; pos += 1
items = []
for _ in range(stack_count):
    item_len = b[pos]; pos += 1
    items.append(b[pos:pos+item_len]); pos += item_len

tacit_script_bytes = items[1]  # witness[1] = script
print(f'[*] 提取 script: {len(tacit_script_bytes)} bytes (期望 185)')
assert len(tacit_script_bytes) == 185

# ── 重算 P2TR ────────────────────────────────────────
tapleaf_data = bytes([0xc0, len(tacit_script_bytes)]) + tacit_script_bytes
tapleaf_hash = tagged_hash(tapleaf_data, 'TapLeaf')
nums_pub     = PublicKey('02' + NUMS_KEY)
p2tr_addr    = nums_pub.get_taproot_address(scripts=tapleaf_hash)

# 核对 commit_3 的实际 P2TR 地址
commit_tx    = requests.get(f'https://blockstream.info/api/tx/{COMMIT_TXID}',
                            proxies=proxies, verify=False, timeout=15).json()
commit_p2tr  = commit_tx['vout'][0]['scriptpubkey_address']
print(f'[*] 重算 P2TR : {p2tr_addr.to_string()}')
print(f'[*] commit P2TR: {commit_p2tr}')
print(f'[*] 地址匹配  : {p2tr_addr.to_string() == commit_p2tr}')
if p2tr_addr.to_string() != commit_p2tr:
    print('[X] P2TR 不匹配，无法继续'); sys.exit(1)

# ── 重新构造 reveal tx ───────────────────────────────
txin = TxInput(COMMIT_TXID, 0)
outs = [TxOutput(TOKEN_VAL, addr_p2wpkh.to_script_pub_key())]
tx   = Transaction([txin], outs, has_segwit=True)

tapleaf_script_obj = Script.from_raw(tacit_script_bytes.hex())
sig = priv.sign_taproot_input(
    tx, 0,
    utxo_scripts=[p2tr_addr.to_script_pub_key()],
    amounts=[COMMIT_VAL],
    script_path=True,
    tapleaf_script=tapleaf_script_obj,
    tapleaf_scripts=tapleaf_hash,
    tweak=False,
)
parity        = 0x01 if p2tr_addr.is_odd else 0x00
control_block = bytes([0xc0 | parity]) + bytes.fromhex(NUMS_KEY)
tx.set_witness(0, TxWitnessInput([sig, tacit_script_bytes.hex(), control_block.hex()]))
raw_reveal = tx.serialize()
print(f'[*] 新 reveal 大小: {len(raw_reveal)//2} bytes')

# ── 广播 ─────────────────────────────────────────────
resp = requests.post('https://blockstream.info/api/tx', data=raw_reveal,
                     proxies=proxies, verify=False, timeout=20)
if resp.status_code == 200:
    print(f'[+] reveal_3 广播成功: {resp.text.strip()}')
else:
    print(f'[X] {resp.status_code}: {resp.text[:300]}')
