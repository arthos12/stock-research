#!/usr/bin/env python3
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

WALLETS = [
    ('wallet3', 'bc1q3mmj3ssgm4dfwen2uyylhmgknfjvvpue2pnjrt'),
    ('wallet4', 'bc1qrjd4y4pu542d3cw2952djsudgpgewxyat2n78z'),
    ('wallet5', 'bc1qm3ekqxqyvl2rfcucg5mw0aun6lc535ttxukcvg'),
]

COMMIT_VAL = 1666
FEE_RATE   = 3.8
commit_fee = int(153 * FEE_RATE) + 1
cost_per   = COMMIT_VAL + commit_fee

for name, addr in WALLETS:
    r = requests.get(f'https://blockstream.info/api/address/{addr}/utxo',
                     proxies=proxies, verify=False, timeout=15)
    utxos = r.json()
    conf   = [u for u in utxos if u.get('status', {}).get('confirmed') and u['value'] > 546]
    unconf = [u for u in utxos if not u.get('status', {}).get('confirmed')]
    total_mintable = sum((u['value'] - 546) // cost_per for u in conf)
    total_val = sum(u['value'] for u in conf)
    print(f'{name}  已确认UTXO: {len(conf)} 个  合计: {total_val} sats  总可mint: {total_mintable} 笔  未确认: {len(unconf)} 个')
    for u in sorted(conf, key=lambda x: x['value'], reverse=True)[:5]:
        n = (u['value'] - 546) // cost_per
        print(f'  {u["txid"][:20]}... vout={u["vout"]} val={u["value"]}  →{n} 笔')
    if len(conf) > 5:
        print(f'  ... 还有 {len(conf)-5} 个')
    print()
