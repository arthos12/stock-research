import requests, sys, io, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

# Print full prf-wallet.js (it's small, 6.5k)
r = requests.get('https://tacit.finance/prf-wallet.js', headers=h, proxies=proxies, verify=False, timeout=30)
print(r.text)
