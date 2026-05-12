import requests, sys, io, re, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

# Fetch prf-wallet.js to understand wallet types supported
r = requests.get('https://tacit.finance/prf-wallet.js', headers=h, proxies=proxies, verify=False, timeout=30)
js = r.text
print(f"prf-wallet.js size: {len(js)} chars")

# Find wallet-related keywords
keywords = ['mnemonic', 'seed', 'xprv', 'xpub', 'WIF', 'wif', 'importKey',
            'createWallet', 'generateKey', 'Unisat', 'unisat', 'Xverse', 'xverse',
            'OKX', 'Leather', 'taproot', 'p2tr', 'schnorr', 'BIP86', 'bip86',
            'BIP39', 'bip39', 'BIP32', 'entropy', 'localStorage', 'sessionStorage']
for kw in keywords:
    idx = js.find(kw)
    if idx >= 0:
        print(f"\n[{kw} @{idx}]: ...{js[max(0,idx-60):idx+120]}...")

# Also check for wallet connect endpoints
print("\n\nWallet-related URLs in prf-wallet.js:")
urls = re.findall(r'https?://[^\s"\'<>]{10,80}', js)
for u in set(urls):
    print(f"  {u}")
