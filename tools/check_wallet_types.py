import requests, sys, io, re, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

r = requests.get('https://tacit.finance/tacit.js', headers=h, proxies=proxies, verify=False, timeout=30)
js = r.text

# Find wallet-related code sections
kws = ['WIF', 'wif', 'importKey', 'importWallet', 'connectWallet',
       'Unisat', 'unisat', 'Xverse', 'OKX', 'okx', 'Leather', 'leather',
       'mnemonic', 'seedPhrase', 'privateKey', 'privKey',
       'getPublicKey', 'walletType', 'wallet_type', 'connect',
       'BitcoinProvider', 'window.bitcoin', 'window.unisat']

for kw in kws:
    idx = js.find(kw)
    if idx >= 0:
        snippet = js[max(0,idx-80):idx+150]
        print(f"\n[{kw}]:\n  ...{snippet}...\n")
