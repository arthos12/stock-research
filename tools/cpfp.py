#!/usr/bin/env python3
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import requests, urllib3
urllib3.disable_warnings()
from dotenv import load_dotenv
from bitcoinutils.setup import setup
from bitcoinutils.transactions import Transaction, TxInput, TxOutput, TxWitnessInput
from bitcoinutils.keys import PrivateKey

ENV_FILE = r"D:\project\.env\tacit_wallet2.env"
proxies  = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

# 父交易参数
PARENT_TXID  = '0e42d7248f60bbbaf7c1a6cd8b3e868c7ea8df132c4d25d5f1f92cef81efb8a8'
PARENT_VSIZE = 389   # vB
PARENT_FEE   = 1167  # sats

# CPFP 子交易输入：花 vout=0（8578 sats）
CHILD_INPUT_VOUT = 0
CHILD_INPUT_VAL  = 8578

TARGET_RATE = 4.2   # sat/vB
CHILD_VSIZE = 110   # vB (1 P2WPKH in, 1 P2WPKH out)

pkg_fee  = int((PARENT_VSIZE + CHILD_VSIZE) * TARGET_RATE) + 1
child_fee = pkg_fee - PARENT_FEE
child_out = CHILD_INPUT_VAL - child_fee

print(f'[*] 打包费率目标: {TARGET_RATE} sat/vB')
print(f'[*] 包总费用: {pkg_fee} sats | 子交易补缴: {child_fee} sats')
print(f'[*] 子交易输出: {child_out} sats')

setup('mainnet')
load_dotenv(ENV_FILE)
priv_hex = os.environ.get('TACIT_PRIV_HEX', '')
priv = PrivateKey(secret_exponent=int(priv_hex, 16))
pub  = priv.get_public_key()
addr_p2wpkh = pub.get_segwit_address()
addr_p2pkh  = pub.get_address()

txin = TxInput(PARENT_TXID, CHILD_INPUT_VOUT)
outs = [TxOutput(child_out, addr_p2wpkh.to_script_pub_key())]
tx = Transaction([txin], outs, has_segwit=True)
sig = priv.sign_segwit_input(tx, 0, addr_p2pkh.to_script_pub_key(), CHILD_INPUT_VAL)
tx.set_witness(0, TxWitnessInput([sig, pub.to_hex()]))
raw = tx.serialize()
print(f'[*] 子交易大小: {len(raw)//2}B')

resp = requests.post('https://blockstream.info/api/tx',
                     data=raw, proxies=proxies, verify=False, timeout=20)
if resp.status_code == 200:
    print(f'[+] CPFP 广播成功! txid: {resp.text.strip()}')
else:
    print(f'[X] 失败 {resp.status_code}: {resp.text[:200]}')
