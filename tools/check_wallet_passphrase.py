import requests, sys, io, re, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

r = requests.get('https://tacit.finance/tacit.js', headers=h, proxies=proxies, verify=False, timeout=30)
js = r.text

# Find passphrase wallet creation code block
idx = js.find('PBKDF2')
while idx >= 0:
    print(f"\n=== PBKDF2 @{idx} ===")
    print(js[max(0,idx-200):idx+400])
    print("...")
    idx = js.find('PBKDF2', idx+1)

# Find passphrase wallet mode
for kw in ['passphrase', 'Passphrase', 'password', 'createPassphrase', 'walletMode', 'WALLET_MODE']:
    idx = js.find(kw)
    if idx >= 0:
        print(f"\n=== {kw} @{idx} ===")
        print(js[max(0,idx-100):idx+300])
