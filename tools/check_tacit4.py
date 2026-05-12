import requests, sys, io, re, json, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
asset_id = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'
proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
base = 'https://tacit-pin.rosscampbell9.workers.dev'

# Find pmint context in JS
r = requests.get('https://tacit.finance/tacit.js', headers=h, proxies=proxies, verify=False, timeout=30)
js = r.text
idx = js.find('pmint')
while idx >= 0:
    snippet = js[max(0,idx-60):idx+120]
    print(f"[pmint @{idx}]: ...{snippet}...")
    idx = js.find('pmint', idx+1)
    if idx > 0 and js.count('pmint', 0, idx) > 15:
        break

print("\n--- Worker endpoints ---")
# The worker is rosscampbell9 - try all reasonable paths
for path in ['/pmints', '/fair-launch', '/discover', '/drops', '/mint',
             f'/asset/{asset_id[:12]}', '/T_PETCH', '/tokens']:
    try:
        r2 = requests.get(f'{base}{path}', headers=h, proxies=proxies, verify=False, timeout=8)
        print(f'{path} -> {r2.status_code}: {r2.text[:200]}')
    except Exception as e:
        print(f'{path} -> ERR: {e}')

# Also check if there's a mainnet vs signet param
for path in ['/assets?network=mainnet', '/assets?network=bitcoin', '/assets?net=mainnet']:
    try:
        r3 = requests.get(f'{base}{path}', headers=h, proxies=proxies, verify=False, timeout=8)
        print(f'{path} -> {r3.status_code}: {r3.text[:200]}')
    except Exception as e:
        print(f'{path} -> ERR: {e}')
