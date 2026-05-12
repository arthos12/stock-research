import requests, sys, io, re, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

r = requests.get('https://tacit.finance/tacit.js', headers=h, proxies=proxies, verify=False, timeout=30)
js = r.text

# Find wallet creation/initialization flow
for kw in ['createWallet', 'newWallet', 'generatePriv', 'getRandomValues',
           'WALLET_KEY', 'wallet-key', 'tacit-wallet', 'tacit-priv',
           'initWallet', 'setupWallet', 'walletCreate', 'PRIV_KEY',
           'localStorage.setItem', 'Export Key', 'exportKey', 'export_key']:
    idx = js.find(kw)
    if idx >= 0:
        print(f"\n=== {kw} @{idx} ===")
        print(js[max(0,idx-150):idx+300])
        print()
