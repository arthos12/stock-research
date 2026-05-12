#!/usr/bin/env python3
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

WALLETS = [
    ('wallet4', 'bc1qrjd4y4pu542d3cw2952djsudgpgewxyat2n78z'),
    ('wallet5', 'bc1qm3ekqxqyvl2rfcucg5mw0aun6lc535ttxukcvg'),
]

FEE_RATE   = 3.8
COMMIT_VAL = 1666
commit_fee = int(153 * FEE_RATE) + 1
cost_per   = COMMIT_VAL + commit_fee

for name, addr in WALLETS:
    r = requests.get(f'https://blockstream.info/api/address/{addr}/utxo',
                     proxies=proxies, verify=False, timeout=15)
    utxos = r.json()
    conf   = [u for u in utxos if u.get('status', {}).get('confirmed') and u['value'] > 546]
    unconf = [u for u in utxos if not u.get('status', {}).get('confirmed')]
    print(f'{name} ({addr})')
    print(f'  已确认可用 UTXO: {len(conf)} 个')
    for u in sorted(conf, key=lambda x: x['value'], reverse=True):
        mints = (u['value'] - 546) // cost_per
        print(f'    {u["txid"][:20]}... vout={u["vout"]} val={u["value"]} sats  →  可mint {mints} 笔')
    print(f'  未确认 UTXO: {len(unconf)} 个')
    if conf:
        best = max(conf, key=lambda x: x['value'])
        need = cost_per * 8 + 546
        print(f'  最大 {best["value"]} sats，mint 8 笔需要 {need} sats → {"✅ 够" if best["value"] >= need else "❌ 不够，最多 " + str((best["value"]-546)//cost_per) + " 笔"}')
    print()
