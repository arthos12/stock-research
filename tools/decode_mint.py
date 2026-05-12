import requests, sys, io, urllib3
urllib3.disable_warnings()
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

FAIR_ID = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'
OP_NAMES = {0x27:'T_PETCH', 0x28:'T_PMINT', 0x25:'T_CXFER', 0x26:'T_AXFER'}

# reveal 交易（含 TACIT script 的那两笔）
txids = [
    '36b272e102d83d23b7206c5cf62b58d81e7cda34fbf88adfd64cedcc5b5205bf',
    'c8958b0a8f0f5f5dba86cefa19067a9bd71d5dcbdfb5cc744fedfcbdb71c1bde',
]

for txid in txids:
    r = requests.get(f'https://mempool.space/api/tx/{txid}', proxies=proxies, verify=False, timeout=15)
    tx = r.json()
    fee = sum(v.get('prevout',{}).get('value',0) for v in tx.get('vin',[])) - sum(v.get('value',0) for v in tx.get('vout',[]))
    confirmed = tx.get('status',{}).get('confirmed', False)
    print(f'txid: {txid}')
    print(f'  fee: {fee} sats | confirmed: {confirmed}')

    for vin in tx.get('vin', []):
        for w in vin.get('witness', []):
            if len(w) < 40:
                continue
            raw = bytes.fromhex(w)
            idx = raw.find(b'TACIT')
            if idx < 0:
                continue
            payload = raw[idx+5:]
            # 结构: [version=0x01] [OP_PUSHDATA1=0x4c] [len] [inner_version?] [opcode] [asset_id 32b] ...
            # 实测偏移: payload[4]=opcode, payload[5:37]=asset_id
            op = payload[4] if len(payload) > 4 else None
            op_name = OP_NAMES.get(op, f'0x{op:02x}' if op else '?')
            asset_id = payload[5:37].hex() if len(payload) > 37 else 'N/A'
            is_fair = asset_id == FAIR_ID
            print(f'  op: {op_name}')
            print(f'  asset_id: {asset_id}')
            print(f'  是 FAIR: {is_fair}')
            if not is_fair and asset_id != 'N/A':
                # 查这个 asset 是什么
                base = 'https://tacit-pin.rosscampbell9.workers.dev'
                try:
                    r2 = requests.get(f'{base}/assets?network=mainnet', proxies=proxies, verify=False, timeout=10)
                    assets = r2.json().get('assets', [])
                    match = next((a for a in assets if a['asset_id'] == asset_id), None)
                    if match:
                        print(f'  ticker: {match.get("ticker")} | decimals: {match.get("decimals")}')
                    else:
                        print(f'  ticker: 未找到')
                except Exception as e:
                    print(f'  查询失败: {e}')
    print()
