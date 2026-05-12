#!/usr/bin/env python3
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

ETCH_TXID_DISPLAY = 'c2542e7fbaa8c0c9fa632d8720ebf0ba602f9cda8a4c4b1e5ca5d9e41acc4067'
ASSET_ID_DISPLAY  = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'

# 已确认成功计入 FAIR 的手动 mint reveal txid
# (wallet3 手动3笔中的第1笔)
MANUAL_REVEAL = '7de5a849a2ad9568b9d91dfc7f6afe387cea983af5bc6022b6068768899fae7d'

tx = requests.get(f'https://mempool.space/api/tx/{MANUAL_REVEAL}',
                  proxies=proxies, verify=False, timeout=15).json()

witness = tx['vin'][0]['witness']
print(f'witness items: {len(witness)}')
for i, w in enumerate(witness):
    print(f'  [{i}] {len(w)//2}B: {w[:40]}...')

# witness[1] = tacit script
b = bytes.fromhex(witness[1])
print(f'\nScript: {len(b)} bytes')

# payload 从 b[46]
payload = b[46:46+b[45]]
p = payload

# etch_txid 在 payload[33:65]
etch_in_script = p[33:65]
print(f'\n=== etch_txid in credited manual mint ===')
print(f'bytes (as stored): {etch_in_script.hex()}')
print()
print(f'ETCH_TXID display (BE): {ETCH_TXID_DISPLAY}')
print(f'ETCH_TXID reversed(LE): {bytes.fromhex(ETCH_TXID_DISPLAY)[::-1].hex()}')
print()
if etch_in_script == bytes.fromhex(ETCH_TXID_DISPLAY):
    print('[OK] script 存的是 display/BE 格式（与我们代码一致）')
elif etch_in_script == bytes.fromhex(ETCH_TXID_DISPLAY)[::-1]:
    print('[!!] script 存的是 reversed/LE 格式（我们代码用的是错的！）')
else:
    print('[??] 都不匹配，值为:', etch_in_script.hex())

# asset_id 在 payload[1:33]
asset_in_script = p[1:33]
print(f'\n=== asset_id in credited manual mint ===')
print(f'bytes (as stored): {asset_in_script.hex()}')
print(f'ASSET_ID display(BE): {ASSET_ID_DISPLAY}')
print(f'ASSET_ID reversed(LE): {bytes.fromhex(ASSET_ID_DISPLAY)[::-1].hex()}')
if asset_in_script == bytes.fromhex(ASSET_ID_DISPLAY):
    print('[OK] display/BE 格式')
elif asset_in_script == bytes.fromhex(ASSET_ID_DISPLAY)[::-1]:
    print('[!!] reversed/LE 格式')
else:
    print('[??] 都不匹配:', asset_in_script.hex())

# 还原 type_byte 和 amount
print(f'\n=== Other payload fields ===')
print(f'type_byte: 0x{p[65]:02x}')
amount = int.from_bytes(p[98:106], 'little')
print(f'amount: {amount} FAIR')
