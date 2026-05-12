import requests, sys, io, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0'}
proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

r = requests.get('https://tacit.finance/tacit.js', headers=h, proxies=proxies, verify=False, timeout=30)
js = r.text

# Find pmint construction — commit+reveal flow
for kw in ['pmint', 'T_PMINT', 'buildPmintTx', 'commitPmint', 'revealPmint',
           'pmintCommit', 'pmintReveal', 'executePmint', 'doMint',
           'sendPmint', 'submitPmint']:
    idx = 0
    count = 0
    while True:
        idx = js.find(kw, idx)
        if idx < 0 or count > 3: break
        print(f"\n=== {kw} @{idx} ===")
        print(js[max(0,idx-80):idx+400])
        idx += 1
        count += 1
