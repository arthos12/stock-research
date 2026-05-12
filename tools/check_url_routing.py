import requests, sys, io, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0'}
proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

r = requests.get('https://tacit.finance/tacit.js', headers=h, proxies=proxies, verify=False, timeout=30)
js = r.text

# Find URL routing and navigation patterns
for kw in ['hashchange', 'location.hash', 'tab=', 'asset=', 'showAsset',
           'openAsset', 'assetModal', 'assetPage', 'assetDetail', 'navigateTo',
           'pushState', 'replaceState', '#tab']:
    idx = js.find(kw)
    if idx >= 0:
        print(f"\n=== {kw} @{idx} ===")
        print(js[max(0,idx-100):idx+300])
