#!/usr/bin/env python3
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from bitcoinutils.setup import setup
from bitcoinutils.transactions import Transaction
from bitcoinutils.keys import PublicKey
from bitcoinutils.utils import tagged_hash

setup('mainnet')

NUMS_KEY    = '50929b74c1a04954b78b4b6035e97a5e078a5a0f28ec96d547bfee9ace803ac0'
COMMIT_ADDR = 'bc1plgr02zdfrgtnjelmdtsje26dc4amkcu67e2zucwa3rg3pq2erw7qk676ha'

lines = open(r'D:\project\reveal_backup_mint3.hex').read().strip().split('\n')
commit_txid = lines[0].split('=', 1)[1]
raw_reveal  = lines[1].split('=', 1)[1]

tx      = Transaction.from_raw(raw_reveal)
witness = tx.witnesses[0].stack  # TxWitnessInput stores items in .stack

sig        = witness[0]
script_hex = witness[1]
ctrl_hex   = witness[2]

print(f'commit_txid : {commit_txid}')
print(f'sig len     : {len(sig)//2} bytes  (expect 64)')
print(f'script len  : {len(script_hex)//2} bytes  (expect 185)')
print(f'ctrl[0]     : 0x{ctrl_hex[:2]}  (0xc0=even, 0xc1=odd)')
ctrl_key    = ctrl_hex[2:66]
nums_match  = (ctrl_key == NUMS_KEY)
print(f'ctrl key    : {ctrl_key}')
print(f'nums match  : {nums_match}')

# 重算 P2TR 地址，验证与 commit vout=0 匹配
script_bytes = bytes.fromhex(script_hex)
tapleaf_data = bytes([0xc0, len(script_bytes)]) + script_bytes
tapleaf_hash = tagged_hash(tapleaf_data, 'TapLeaf')
nums_pub     = PublicKey('02' + NUMS_KEY)
p2tr_addr    = nums_pub.get_taproot_address(scripts=tapleaf_hash)

print()
print(f'derived P2TR : {p2tr_addr.to_string()}')
print(f'commit P2TR  : {COMMIT_ADDR}')
print(f'match        : {p2tr_addr.to_string() == COMMIT_ADDR}')
