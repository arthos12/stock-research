import requests, sys, io, re, json, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
asset_id = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'

# Try via proxy explicitly (Mihomo at 7897)
proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

endpoints = [
    f'https://api.tacit.finance/pmint/{asset_id}',
    f'https://api.tacit.finance/asset/{asset_id}',
    f'https://api.tacit.finance/assets',
    f'https://tacit-pin.rosscampbell9.workers.dev/pmint/{asset_id}',
]
for url in endpoints:
    try:
        r = requests.get(url, headers=h, proxies=proxies, verify=False, timeout=15)
        print(f"OK {url} -> {r.status_code}: {r.text[:400]}")
    except Exception as e:
        print(f"ERR {url} -> {e}")

# Also try fetching actual JS bundle (Vite/React apps load from /)
try:
    r = requests.get('https://tacit.finance/', headers=h, proxies=proxies, verify=False, timeout=15)
    html = r.text
    # Look for script tags
    scripts = re.findall(r'<script[^>]+src="([^"]+)"', html)
    links = re.findall(r'href="([^"]+\.js)"', html)
    print(f"\nHome page scripts: {scripts[:10]}")
    print(f"Home page links: {links[:10]}")
    # Search for API URL in HTML
    api_refs = re.findall(r'(https?://[a-zA-Z0-9\-\.]+(?:\.dev|\.finance|\.com)/[a-z])', html)
    print(f"API refs in HTML: {set(api_refs)}")
except Exception as e:
    print(f"Homepage ERR: {e}")
