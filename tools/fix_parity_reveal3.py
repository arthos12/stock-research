#!/usr/bin/env python3
"""
尝试翻转 control block parity 位后广播 reveal_3
当 p2tr_addr.is_odd 返回错误值时，parity 翻转可以修复 Witness hash mismatch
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

ENV_FILE    = r"D:\project\.env\tacit_wallet3.env"
WALLET_ADDR = 'bc1q3mmj3ssgm4dfwen2uyylhmgknfjvvpue2pnjrt'
NUMS_KEY    = '50929b74c1a04954b78b4b6035e97a5e078a5a0f28ec96d547bfee9ace803ac0'
COMMIT_TXID = '7daf4bdd68a9896739744d1b89067a662d4a3aed012396baf0652e875812fbea'
COMMIT_VAL  = 1666
TOKEN_VAL   = 546
proxies     = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

setup('mainnet')
load_dotenv(ENV_FILE)
priv_hex = os.environ.get('TACIT_PRIV_HEX', '')
priv = PrivateKey(secret_exponent=int(priv_hex, 16))
pub  = priv.get_public_key()
addr_p2wpkh = pub.get_segwit_address()

# 从备份提取 tacit_script
lines = open(r'D:\project\reveal_backup_mint3.hex').read().strip().split('\n')
raw_backup = lines[1].split('=', 1)[1]
b = bytes.fromhex(raw_backup)
pos = 6
pos += 1 + 41
vout_count = b[pos]; pos += 1
for _ in range(vout_count):
    pos += 8 + 1 + b[pos + 8]
stack_count = b[pos]; pos += 1
items = []
for _ in range(stack_count):
    item_len = b[pos]; pos += 1
    items.append(b[pos:pos+item_len]); pos += item_len

tacit_script_bytes = items[1]

# 重算 P2TR
tapleaf_data = bytes([0xc0, len(tacit_script_bytes)]) + tacit_script_bytes
tapleaf_hash = tagged_hash(tapleaf_data, 'TapLeaf')
nums_pub     = PublicKey('02' + NUMS_KEY)
p2tr_addr    = nums_pub.get_taproot_address(scripts=tapleaf_hash)
print(f'[*] is_odd={p2tr_addr.is_odd}  address={p2tr_addr.to_string()}')

def build_and_broadcast(parity_override):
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
    ctrl = bytes([0xc0 | parity_override]) + bytes.fromhex(NUMS_KEY)
    tx.set_witness(0, TxWitnessInput([sig, tacit_script_bytes.hex(), ctrl.hex()]))
    raw = tx.serialize()
    print(f'  ctrl[0]=0x{ctrl[0]:02x}  size={len(raw)//2}B')
    resp = requests.post('https://blockstream.info/api/tx', data=raw,
                         proxies=proxies, verify=False, timeout=20)
    if resp.status_code == 200:
        print(f'  [+] 成功: {resp.text.strip()}')
        return True
    else:
        print(f'  [X] {resp.status_code}: {resp.text[:200]}')
        return False

print('\n[试 1] parity = is_odd (原始):')
build_and_broadcast(1 if p2tr_addr.is_odd else 0)

print('\n[试 2] parity 翻转:')
build_and_broadcast(0 if p2tr_addr.is_odd else 1)
