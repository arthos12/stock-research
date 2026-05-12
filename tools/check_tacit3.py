import requests, sys, io, re, json, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
asset_id = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'
proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

# Fetch the main JS bundle to find API base URL
r = requests.get('https://tacit.finance/tacit.js', headers=h, proxies=proxies, verify=False, timeout=30)
js = r.text
print(f"tacit.js size: {len(js)} chars")

# Search for API base URLs and worker URLs
patterns = [
    r'https://[a-zA-Z0-9\-]+\.workers\.dev',
    r'https://api\.[a-zA-Z]+\.[a-zA-Z]+',
    r'"(pmint|petch|T_PETCH|fair.launch|asset_id)"',
    r'FAIR_ASSET|asset_id|pmint',
]
for pat in patterns:
    hits = re.findall(pat, js)
    if hits:
        print(f"\n[{pat}]:", set(hits[:20]))

# Also search for the short asset prefix
idx = js.find('c4a678d6d674')
if idx >= 0:
    print(f"\nFound c4a678d6d674 at index {idx}:")
    print(js[max(0,idx-100):idx+200])
else:
    print("\nc4a678d6d674 not found in JS")

# Find all https URLs in JS
all_urls = re.findall(r'https://[a-zA-Z0-9\-\.]+(?:\.dev|\.finance|\.xyz|\.io)', js)
print(f"\nAll HTTPS domains: {set(all_urls)}")
