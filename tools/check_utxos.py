#!/usr/bin/env python3
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

WALLET = 'bc1q3mmj3ssgm4dfwen2uyylhmgknfjvvpue2pnjrt'
r = requests.get(f'https://blockstream.info/api/address/{WALLET}/utxo',
                 proxies=proxies, verify=False, timeout=15)
utxos = r.json()

mintable = [u for u in utxos if u['value'] > 546 and u.get('status', {}).get('confirmed')]
tokens   = [u for u in utxos if u['value'] == 546]
unconf   = [u for u in utxos if not u.get('status', {}).get('confirmed')]

print(f'可用 UTXO（>546 sats，已确认）: {len(mintable)} 个')
for u in sorted(mintable, key=lambda x: x['value'], reverse=True):
    txid_short = u['txid'][:20]
    print(f'  {txid_short}... vout={u["vout"]} val={u["value"]} sats')

print(f'\nFAIR token UTXO（546 sats）: {len(tokens)} 个')
print(f'未确认 UTXO: {len(unconf)} 个')

COMMIT_VAL = 1666
FEE_RATE   = 6.8
commit_fee = int(153 * FEE_RATE) + 1
cost_per   = COMMIT_VAL + commit_fee

print(f'\n每笔 mint 成本: {cost_per} sats (commit {COMMIT_VAL} + fee {commit_fee})')

if mintable:
    best = max(mintable, key=lambda x: x['value'])
    chain_mints = (best['value'] - 546) // cost_per
    print(f'最大 UTXO {best["value"]} sats → 链式最多可 mint: {chain_mints} 笔')
    total_val = sum(u['value'] for u in mintable)
    print(f'全部 UTXO 合计: {total_val} sats')
