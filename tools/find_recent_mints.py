#!/usr/bin/env python3
"""查找最近其他地址成功的 FAIR mint，检查 commit 金额和 reveal 结构"""
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

ASSET_ID  = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'
ETCH_TXID = 'c2542e7fbaa8c0c9fa632d8720ebf0ba602f9cda8a4c4b1e5ca5d9e41acc4067'

# 找最近成功 mint：查包含 TACIT 脚本的最近已确认交易
# 策略：用已知的 etch_txid 字节在 witness 脚本里匹配，找最近的 FAIR mint reveals

# 先从 tacit.finance indexer 找
endpoints = [
    f'https://api.tacit.finance/v1/token/{ASSET_ID}/mints',
    f'https://api.tacit.finance/tokens/{ASSET_ID}/mints',
    f'https://api.tacit.finance/asset/{ASSET_ID}',
    f'https://tacit.finance/api/v1/tokens',
    f'https://indexer.tacit.finance/token/{ASSET_ID}',
]

for url in endpoints:
    try:
        r = requests.get(url, proxies=proxies, verify=False, timeout=10)
        if r.status_code == 200:
            print(f'[OK] {url}')
            print(r.text[:500])
            break
        else:
            print(f'[{r.status_code}] {url}')
    except Exception as e:
        print(f'[ERR] {url}: {e}')

print()
# 方案B：查看包含 NUMS key 的最近 P2TR spend
# 链上找: 我们的手动 mint reveal 的 commit 在哪

# 手动 mint1 reveal: 7de5a849...
# 它的输入是 commit txid
r2 = requests.get('https://mempool.space/api/tx/7de5a849a2ad9568b9d91dfc7f6afe387cea983af5bc6022b6068768899fae7d',
                  proxies=proxies, verify=False, timeout=15).json()
commit_txid = r2['vin'][0]['txid']
commit_vout = r2['vin'][0]['vout']
print(f'Manual mint1 commit: {commit_txid} vout={commit_vout}')

# 找 commit tx
rc = requests.get(f'https://mempool.space/api/tx/{commit_txid}',
                  proxies=proxies, verify=False, timeout=15).json()
print(f'  commit block: {rc["status"]["block_height"]}')
for i, o in enumerate(rc['vout']):
    print(f'  out[{i}]: {o["value"]} sats  type={o["scriptpubkey_type"]}')

# 再找一个最近的 FAIR mint（非 wallet3）—— 找 etch tx 的 spend 记录
print()
print('找 FAIR etch txid 最近的 reveal TX...')
# 搜 mempool.space 的 outspends
r3 = requests.get(f'https://mempool.space/api/address/bc1qhnp5tfsw8s55uctd5wvyvj4ky8shaf6r7ngfwh/txs',
                  proxies=proxies, verify=False, timeout=15)
if r3.status_code == 200:
    etch_addr_txs = r3.json()
    print(f'etch output address txs: {len(etch_addr_txs)}')
    if etch_addr_txs:
        for tx in etch_addr_txs[:3]:
            print(f'  {tx["txid"]}  block={tx["status"].get("block_height")}')
