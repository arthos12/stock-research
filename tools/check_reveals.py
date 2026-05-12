#!/usr/bin/env python3
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

# 最近三批 reveal txids
reveals = {
    '2笔(6.8)': ['8e79d5a7ee510f18ccb613c4ed6a6b846c2240c6e269224cad5b67432ceaf7ba',
                  'accfccb0a49fdba8f4e91bcf1d8886ad4953e255088e4198d62b568edd710401'],
    '4笔(7.2)': ['c52e8e6010df8160ae6bd0bbfc2900527098009ae94200aa30bee9ed725d487a',
                  'e6d4aaab0c9b185b103ecea30ef29947507c610f114bccb1c0e54efa621e8683',
                  '283708f7c74bafe56e3ff70c60d7f7bcb8221ef036272db5dd02cff31dc9912d',
                  '2ae4131d9418d37c2c2b756816833acb34e1602662cecd5addc4cf8237dc3fe8'],
    '8笔(6.5)': ['22e6fff3994190b88ccfa5aea86fae70c83e5acd1e3a290d8d537dbbc9f98e20',
                  '2b1bb515149131d8d181ddf39a2c05fa8b1a5b5762baf1221275c20e8044b811',
                  '292915f856edf6b65d6bd617d9ab54f81610868421baf21e571fe177197ca8ff',
                  'b2df8a9b8ea0fd78b56abc3b0f7038acdf600be11bab61b4901047cd60a66780',
                  'c916ba3c09f04aaa0eed10bf5f84bb24d2e90008bbec9d15736cd850fd9e1a7a',
                  'a074d5f3f19d2ae141404591546e256d9735aabc2897750ab56d1eaaf81759b7',
                  'e7600952ffbea3e48feedc84ab5b9224a7b53f58ed2794afa84682287c414dc4',
                  'f459f03db526def8d91efd6ec64e3547febdb283b89043ecc41ac2b529d6821d'],
}

# 获取当前最新区块高度
tip = requests.get('https://mempool.space/api/blocks/tip/height',
                   proxies=proxies, verify=False, timeout=10).json()
print(f'当前最新区块: {tip}\n')

for batch, txids in reveals.items():
    print(f'=== {batch} ===')
    for txid in txids:
        r = requests.get(f'https://mempool.space/api/tx/{txid}',
                         proxies=proxies, verify=False, timeout=10).json()
        status = r.get('status', {})
        if status.get('confirmed'):
            block = status['block_height']
            depth = tip - block + 1
            flag = '✅' if depth >= 3 else f'⏳ 还差 {3-depth} 个区块'
            print(f'  {txid[:16]}... block={block} 深度={depth} {flag}')
        else:
            print(f'  {txid[:16]}... 未确认（mempool 中）')
    print()
