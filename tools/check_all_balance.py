#!/usr/bin/env python3
import sys, io, requests, urllib3, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

WALLETS = [
    ('wallet1', 'bc1q6h3ste7pnl80frhwjv7kfxqcmqp3x0tpfgn4jj'),
    ('wallet2', 'bc1qg2mf7gsp4ewnpydv8aw0wss8qxavllje6pfue8'),
    ('wallet3', 'bc1q3mmj3ssgm4dfwen2uyylhmgknfjvvpue2pnjrt'),
    ('wallet4', 'bc1qrjd4y4pu542d3cw2952djsudgpgewxyat2n78z'),
    ('wallet5', 'bc1qm3ekqxqyvl2rfcucg5mw0aun6lc535ttxukcvg'),
]

COMMIT_VAL = 1666
FEE_RATE   = 3.8
commit_fee = int(153 * FEE_RATE) + 1
cost_per   = COMMIT_VAL + commit_fee

total_conf = 0
total_mintable = 0

for name, addr in WALLETS:
    utxos = requests.get(f'https://mempool.space/api/address/{addr}/utxo',
                         proxies=proxies, verify=False, timeout=15).json()
    time.sleep(0.5)
    conf_utxos  = [u for u in utxos if u.get('status',{}).get('confirmed')]
    unconf_utxos= [u for u in utxos if not u.get('status',{}).get('confirmed')]
    conf_bal    = sum(u['value'] for u in conf_utxos)
    unconf_bal  = sum(u['value'] for u in unconf_utxos)
    mintable    = sum((u['value'] - 546) // cost_per for u in conf_utxos if u['value'] > 546)
    tokens      = len([u for u in conf_utxos if u['value'] == 546])

    total_conf     += conf_bal
    total_mintable += mintable

    unconf_str = f'  未确认+{unconf_bal}' if unconf_bal else ''
    print(f'{name}  确认余额: {conf_bal:>10} sats  可mint: {mintable:>3} 笔  token: {tokens}{unconf_str}')

print(f'\n合计确认余额: {total_conf} sats ({total_conf/100000000:.6f} BTC)  总可mint: {total_mintable} 笔')
