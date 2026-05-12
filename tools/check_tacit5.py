import requests, sys, io, re, json, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
asset_id = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'
proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
base = 'https://tacit-pin.rosscampbell9.workers.dev'

# Get mainnet assets list
r = requests.get(f'{base}/assets?network=mainnet', headers=h, proxies=proxies, verify=False, timeout=15)
data = r.json()
assets = data.get('assets', [])
print(f"Mainnet assets: {data['count']}")

# Find FAIR
fair = None
for a in assets:
    if a['asset_id'].startswith('c4a678d6d674') or a.get('ticker') == 'FAIR':
        fair = a
        print(f"\n=== FOUND FAIR ===")
        print(json.dumps(a, indent=2, ensure_ascii=False))

if not fair:
    print("\nFAIR not in mainnet asset list yet")
    print("All tickers:", [a.get('ticker') for a in assets])

# Try the pmints endpoint directly
print("\n--- pmints endpoint ---")
url = f'{base}/assets/{asset_id}/pmints?network=mainnet'
r2 = requests.get(url, headers=h, proxies=proxies, verify=False, timeout=15)
print(f"pmints -> {r2.status_code}: {r2.text[:500]}")

# Also try ?credited=1 (mentioned in the JS)
url3 = f'{base}/assets/{asset_id}/pmints?network=mainnet&credited=1'
r3 = requests.get(url3, headers=h, proxies=proxies, verify=False, timeout=15)
print(f"pmints?credited=1 -> {r3.status_code}: {r3.text[:300]}")

# Try asset endpoint with mainnet
url4 = f'{base}/assets/{asset_id}?network=mainnet'
r4 = requests.get(url4, headers=h, proxies=proxies, verify=False, timeout=15)
print(f"asset?network=mainnet -> {r4.status_code}: {r4.text[:500]}")
