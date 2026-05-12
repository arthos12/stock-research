#!/usr/bin/env python3
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

WALLET2 = 'bc1qg2mf7gsp4ewnpydv8aw0wss8qxavllje6pfue8'

tip = requests.get('https://mempool.space/api/blocks/tip/height',
                   proxies=proxies, verify=False, timeout=10).json()
print(f'当前区块: {tip}\n')

r = requests.get(f'https://mempool.space/api/address/{WALLET2}/txs',
                 proxies=proxies, verify=False, timeout=15)
txs = r.json()

unconf = [t for t in txs if not t.get('status', {}).get('confirmed')]
conf   = [t for t in txs if t.get('status', {}).get('confirmed')]

print(f'未确认交易: {len(unconf)} 笔')
for tx in unconf:
    fee      = tx.get('fee', 0)
    weight   = tx.get('weight', 0)
    vsize    = (weight + 3) // 4 if weight else tx.get('size', 0)
    fee_rate = fee / vsize if vsize else 0
    vin  = tx['vin']
    vout = tx['vout']
    print(f'\n  txid : {tx["txid"]}')
    print(f'  fee  : {fee} sats  vsize≈{vsize}  rate≈{fee_rate:.1f} sat/vB')
    print(f'  ins  : {len(vin)}  outs: {len(vout)}')
    for i, o in enumerate(vout):
        print(f'    out[{i}]: {o["value"]} sats  {o["scriptpubkey_type"]}')
    # RBF 标志
    rbf = any(inp.get('sequence', 0xffffffff) < 0xfffffffe for inp in vin)
    print(f'  RBF  : {"✅ 可加速" if rbf else "❌ 未启用 RBF"}')
    # 输入来自哪里
    for i, inp in enumerate(vin):
        print(f'    in[{i}]: {inp["txid"][:20]}... vout={inp["vout"]}')

print(f'\n已确认交易: {len(conf)} 笔（最近3笔）')
for tx in conf[:3]:
    blk = tx['status']['block_height']
    print(f'  {tx["txid"][:20]}... block={blk} 深度={tip-blk+1}')
