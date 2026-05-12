#!/usr/bin/env python3
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

def get_tx(txid):
    return requests.get(f'https://mempool.space/api/tx/{txid}',
                        proxies=proxies, verify=False, timeout=15).json()

WALLET3 = 'bc1q3mmj3ssgm4dfwen2uyylhmgknfjvvpue2pnjrt'

# 获取 wallet3 全部交易
r = requests.get(f'https://mempool.space/api/address/{WALLET3}/txs',
                 proxies=proxies, verify=False, timeout=20)
txs = r.json()

print(f'wallet3 近期交易数: {len(txs)}')
print()

# 按 block 分组，只看 reveal tx（输入是 P2TR，输出是 546 sats P2WPKH）
reveals = []
for tx in txs:
    block = tx.get('status', {}).get('block_height', 'unconfirmed')
    vout = tx.get('vout', [])
    vin  = tx.get('vin', [])
    # reveal tx 特征: 1 input (P2TR), 1 output (546 sats)
    if (len(vin) == 1 and len(vout) == 1 and
        vout[0].get('value') == 546 and
        len(vin[0].get('witness', [])) == 3):
        txid = tx['txid']
        reveals.append((block, txid))

# 按 block 排序
reveals.sort(key=lambda x: (x[0] if isinstance(x[0], int) else 9999999))
print('=== Reveal 交易（按 block 排序）===')
for block, txid in reveals:
    print(f'  block {block}: {txid}')

print()
# 统计每个 block 有几笔 reveal
from collections import Counter
block_counts = Counter(block for block, _ in reveals)
print('=== 每 block 的 reveal 数量 ===')
for block, cnt in sorted(block_counts.items()):
    print(f'  block {block}: {cnt} reveals')

# 手动 mint（已计入）block
print()
print('参考: 手动 mint block 948633')
