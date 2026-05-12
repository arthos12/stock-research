import requests, sys, io, re, json, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
h = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
asset_id = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'
proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}
base = 'https://tacit-pin.rosscampbell9.workers.dev'

# Full pmints data
r = requests.get(f'{base}/assets/{asset_id}/pmints?network=mainnet', headers=h, proxies=proxies, verify=False, timeout=15)
data = r.json()

cap       = int(data['cap_amount'])
per_mint  = int(data['mint_limit'])
minted    = int(data['cumulative_minted'])
credited  = int(data['credited_count'])
pending   = int(data['pending_count'])
tip       = int(data['tip'])
overflow  = int(data['cap_overflow_count'])
pmints    = data.get('pmints', [])

total_mints = cap // per_mint
remaining   = total_mints - credited

print("=" * 50)
print("FAIR 公开 Mint 状态 (mainnet)")
print("=" * 50)
print(f"总供应量:      {cap:,} FAIR")
print(f"每次 mint:     {per_mint} FAIR")
print(f"总 mint 次数:  {total_mints:,}")
print(f"已 mint (确认): {credited:,}  ({minted:,} FAIR)")
print(f"待确认:         {pending}")
print(f"剩余 mint 次数: {remaining:,}")
print(f"进度:          {credited/total_mints*100:.3f}%")
print(f"当前区块高度:  {tip:,}")
print(f"确认深度要求:  {data['confirmation_depth']} 个区块")
print(f"cap overflow:  {overflow}")
print(f"已记录 pmint 条目: {len(pmints)}")

# Recent pmints
print(f"\n最近 {min(5, len(pmints))} 条 mint 记录:")
for p in pmints[:5]:
    print(f"  txid: {p.get('mint_txid','?')[:16]}... | 状态: {p.get('status','?')}")

# Drops with mainnet
r2 = requests.get(f'{base}/drops?network=mainnet', headers=h, proxies=proxies, verify=False, timeout=10)
drops = r2.json()
print(f"\n/drops?network=mainnet -> count={drops.get('count',0)}")
for d in drops.get('drops', [])[:5]:
    print(f"  {d}")
