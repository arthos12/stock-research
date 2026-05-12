#!/usr/bin/env python3
"""
钱包2 CPFP 加速脚本
花费 0e42d724 的一个未花费输出，拉动整个包到目标费率
"""
import sys, io, os, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()

from dotenv import load_dotenv
from bitcoinutils.setup import setup
from bitcoinutils.keys import PrivateKey, PublicKey
from bitcoinutils.transactions import Transaction, TxInput, TxOutput, TxWitnessInput

ENV_FILE    = r"D:\project\.env\tacit_wallet2.env"
WALLET_ADDR = 'bc1qg2mf7gsp4ewnpydv8aw0wss8qxavllje6pfue8'
TARGET_RATE = 6.2   # sat/vB 目标费率

proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

setup('mainnet')
load_dotenv(ENV_FILE)
priv_hex = os.environ.get('TACIT_PRIV_HEX', '')
if not priv_hex:
    print('[X] TACIT_PRIV_HEX 未找到'); sys.exit(1)

priv        = PrivateKey(secret_exponent=int(priv_hex, 16))
pub         = priv.get_public_key()
addr_p2wpkh = pub.get_segwit_address()
addr_p2pkh  = pub.get_address()
assert addr_p2wpkh.to_string() == WALLET_ADDR
print(f'[*] 钱包2 校验通过')

def get_tx(txid):
    return requests.get(f'https://mempool.space/api/tx/{txid}',
                        proxies=proxies, verify=False, timeout=15).json()

# ── 卡住的交易链 ─────────────────────────────────────────────
STUCK_TXS = {
    '9956e18b687141bce2b38e6d612fda1224f1b14e2b74e9ed516bc02c28c06849': (153, 306),
    '2011b00a729f19303e1120b21c489125e49620b9c441fcad269a2c3f4e917d0a': (154, 308),
    '0e42d7248f60bbbaf7c1a6cd8b3e868c7ea8df132c4d25d5f1f92cef81efb8a8': (389, 1167),
    '1b727a9b148802751c00e5968e7182e1e056b4c3e06dac2f8ce4d99a6f27921a': (110, 929),
    'cc21f44781aeabc4913956c32195586804714ab671689d43bc26381949c94267': (153, 1071),
    'b383aa3008e55553a5d03df17eefb838311035254951cf5312a14fed98ea26e5': (154, 1120),
}

total_vsize     = sum(v for v, _ in STUCK_TXS.values())
total_fees_paid = sum(f for _, f in STUCK_TXS.values())
print(f'\n[*] 卡住的包: {len(STUCK_TXS)} 笔')
print(f'    合计 vsize: {total_vsize} vB  已付费: {total_fees_paid} sats  当前包费率: {total_fees_paid/total_vsize:.1f} sat/vB')

# ── 找 0e42d724 的未花费输出 ──────────────────────────────────
SPLIT_TXID = '0e42d7248f60bbbaf7c1a6cd8b3e868c7ea8df132c4d25d5f1f92cef81efb8a8'
split_tx = get_tx(SPLIT_TXID)

# 检查哪些 vout 已被花费
spent_vouts = set()
for txid in ['1b727a9b148802751c00e5968e7182e1e056b4c3e06dac2f8ce4d99a6f27921a',
             'cc21f44781aeabc4913956c32195586804714ab671689d43bc26381949c94267']:
    t = get_tx(txid)
    for vin in t['vin']:
        if vin['txid'] == SPLIT_TXID:
            spent_vouts.add(vin['vout'])

print(f'\n[*] Split tx 输出 {len(split_tx["vout"])} 个，已花费 vout={sorted(spent_vouts)}')

# 选第一个未花费的输出
cpfp_vout = None
cpfp_val  = None
for i, out in enumerate(split_tx['vout']):
    if i not in spent_vouts and out['value'] > 1000:
        cpfp_vout = i
        cpfp_val  = out['value']
        break

if cpfp_vout is None:
    print('[X] 没有可用的未花费 split 输出'); sys.exit(1)

print(f'[*] 使用 split vout={cpfp_vout}  val={cpfp_val} sats')

# ── 计算 CPFP 需要付多少费 ────────────────────────────────────
# P2WPKH 输入 + P2WPKH 输出：vsize ≈ 110 vB
cpfp_vsize = 110
total_vsize_with_cpfp = total_vsize + cpfp_vsize
required_fees = int(total_vsize_with_cpfp * TARGET_RATE) + 1
cpfp_fee = required_fees - total_fees_paid
change   = cpfp_val - cpfp_fee

print(f'\n[*] CPFP 计算:')
print(f'    包总 vsize (含 CPFP): {total_vsize_with_cpfp} vB')
print(f'    目标费率: {TARGET_RATE} sat/vB → 总费: {required_fees} sats')
print(f'    已付: {total_fees_paid} sats → CPFP 补差: {cpfp_fee} sats')
print(f'    CPFP 输入: {cpfp_val} sats  输出找零: {change} sats')

if change < 546:
    print(f'[X] 找零 {change} sats 低于 dust 限制，中止'); sys.exit(1)

# ── 构造 CPFP 交易 ────────────────────────────────────────────
txin   = TxInput(SPLIT_TXID, cpfp_vout)
txout  = TxOutput(change, addr_p2wpkh.to_script_pub_key())
tx     = Transaction([txin], [txout], has_segwit=True)
sig    = priv.sign_segwit_input(tx, 0, addr_p2pkh.to_script_pub_key(), cpfp_val)
tx.set_witness(0, TxWitnessInput([sig, pub.to_hex()]))
raw    = tx.serialize()
actual_vsize = (len(bytes.fromhex(raw)) * 3 + len(bytes.fromhex(raw))) // 4  # approx

print(f'\n[*] CPFP tx raw: {len(raw)//2} bytes')
print(f'    实际 vsize ≈ {actual_vsize} vB  fee: {cpfp_fee} sats  rate: {cpfp_fee/cpfp_vsize:.1f} sat/vB')
print(f'    整包提速后费率: {(total_fees_paid+cpfp_fee)/(total_vsize+cpfp_vsize):.2f} sat/vB')

# ── 广播 ──────────────────────────────────────────────────────
print(f'\n广播 CPFP 交易...')
resp = requests.post('https://blockstream.info/api/tx', data=raw,
                     proxies=proxies, verify=False, timeout=20)
if resp.status_code == 200:
    txid = resp.text.strip()
    print(f'[+] CPFP 广播成功: {txid}')
    print(f'[*] 整个包（6笔）现在费率 ≈ {TARGET_RATE} sat/vB，下个区块应会确认')
else:
    print(f'[X] 广播失败 {resp.status_code}: {resp.text[:300]}')
