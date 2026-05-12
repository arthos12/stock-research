import requests, sys, io, re, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
asset_id = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'

# Fetch homepage
r = requests.get('https://tacit.finance/', headers=h, timeout=15)
html = r.text

# Find worker/API URLs
worker_hits = re.findall(r'[a-z0-9\-]+\.workers\.dev', html)
print("Workers domains:", set(worker_hits))

# Find JS bundles
js_urls = re.findall(r'src="(/[^"]+\.js)"', html)
print("JS bundles:", js_urls[:10])

# Try to find the backend URL in JS
if js_urls:
    for js_url in js_urls[:3]:
        try:
            r2 = requests.get(f'https://tacit.finance{js_url}', headers=h, timeout=15)
            js = r2.text
            # Look for worker URLs and API base
            api_hits = re.findall(r'https://[a-z0-9\-\.]+\.[a-z]{2,6}/[a-z]', js)
            worker2 = re.findall(r'[a-z0-9\-]+\.workers\.dev', js)
            pmint = re.findall(r'pmint|petch|fair.launch|T_PETCH', js, re.IGNORECASE)
            print(f"\n{js_url}: api_hits={set(api_hits)}, workers={set(worker2)}, pmint_kw={set(pmint)}")
        except Exception as e:
            print(f"{js_url}: {e}")

# Try bypassing proxy for api.tacit.finance using HTTP
try:
    s = requests.Session()
    s.verify = False
    r3 = s.get(f'https://api.tacit.finance/pmint/{asset_id}', headers=h, timeout=10)
    print(f"\napi.tacit.finance/pmint -> {r3.status_code}: {r3.text[:300]}")
except Exception as e:
    print(f"\napi.tacit.finance -> {e}")
