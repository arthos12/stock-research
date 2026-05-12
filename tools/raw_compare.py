#!/usr/bin/env python3
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

def get_witness(txid):
    tx = requests.get(f'https://mempool.space/api/tx/{txid}',
                      proxies=proxies, verify=False, timeout=15).json()
    w = tx['vin'][0]['witness']
    return w

# 手动（计入）
MANUAL_TXID = '7de5a849a2ad9568b9d91dfc7f6afe387cea983af5bc6022b6068768899fae7d'
# 链式（失败，最新一笔）
CHAIN_TXID  = 'f051ce23e889f595ca1892650c66cec2194718f5d829bd3edc3a886c2bb8b174'

print(f'Fetching manual: {MANUAL_TXID[:16]}...')
mw = get_witness(MANUAL_TXID)
print(f'Fetching chain:  {CHAIN_TXID[:16]}...')
cw = get_witness(CHAIN_TXID)

print()
print('=== Witness item count ===')
print(f'  manual: {len(mw)}')
print(f'  chain:  {len(cw)}')

for i in range(max(len(mw), len(cw))):
    m = mw[i] if i < len(mw) else '(missing)'
    c = cw[i] if i < len(cw) else '(missing)'
    same = '✓' if m == c else '✗ DIFF'
    print(f'\n=== witness[{i}] len: manual={len(m)//2 if m!="(missing)" else "?"} chain={len(c)//2 if c!="(missing)" else "?"} {same} ===')
    if m != c and m != '(missing)' and c != '(missing)':
        mb = bytes.fromhex(m)
        cb = bytes.fromhex(c)
        # 找第一个不同的字节
        for j in range(min(len(mb), len(cb))):
            if mb[j] != cb[j]:
                print(f'  First diff at byte [{j}]: manual=0x{mb[j]:02x} chain=0x{cb[j]:02x}')
                print(f'  manual ctx: {mb[max(0,j-4):j+8].hex()}')
                print(f'  chain  ctx: {cb[max(0,j-4):j+8].hex()}')
                break
        # control block 分析
        if i == 2:
            print(f'  manual ctrl[0]: 0x{mb[0]:02x}  (parity={mb[0] & 1})')
            print(f'  chain  ctrl[0]: 0x{cb[0]:02x}  (parity={cb[0] & 1})')
            print(f'  manual internal_key: {mb[1:].hex()}')
            print(f'  chain  internal_key: {cb[1:].hex()}')
    elif m == c:
        print(f'  (identical)')

# 脚本完整 hex 对比（witness[1]）
print()
print('=== Full script hex ===')
if len(mw) > 1 and len(cw) > 1:
    ms = mw[1]
    cs = cw[1]
    if ms == cs:
        print('IDENTICAL')
    else:
        mb = bytes.fromhex(ms)
        cb = bytes.fromhex(cs)
        print('DIFFER:')
        print(f'  manual: {ms}')
        print(f'  chain:  {cs}')
        print()
        print('Byte-by-byte diff:')
        for j in range(max(len(mb), len(cb))):
            mv = mb[j] if j < len(mb) else -1
            cv = cb[j] if j < len(cb) else -1
            if mv != cv:
                print(f'  [{j:3d}]: manual=0x{mv:02x} chain=0x{cv:02x}')
