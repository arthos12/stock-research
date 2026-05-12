#!/usr/bin/env python3
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

def get_script(txid):
    tx = requests.get(f'https://blockstream.info/api/tx/{txid}',
                      proxies=proxies, verify=False, timeout=15).json()
    return bytes.fromhex(tx['vin'][0]['witness'][1])

def decode_script(b, label):
    print(f'=== {label} ===')
    print(f'script len    : {len(b)} bytes')
    print(f'[0]   push32  : 0x{b[0]:02x}')
    print(f'[1:33] xonly  : {b[1:33].hex()}')
    print(f'[33]  CHECKSIG: 0x{b[33]:02x}')
    print(f'[34]  OP_0    : 0x{b[34]:02x}')
    print(f'[35]  OP_IF   : 0x{b[35]:02x}')
    print(f'[36]  push5   : 0x{b[36]:02x}')
    print(f'[37:42] tag   : {b[37:42]}')
    print(f'[42]  push1   : 0x{b[42]:02x}')
    print(f'[43]  ver     : 0x{b[43]:02x}')
    print(f'[44]  PDATA1  : 0x{b[44]:02x}')
    print(f'[45]  plen    : {b[45]} bytes')
    p = b[46:46+138]
    print(f'payload[0]     op        : 0x{p[0]:02x}  (T_PMINT=0x28)')
    print(f'payload[1:33]  asset_id  : {p[1:33].hex()}')
    print(f'payload[33:65] etch_txid : {p[33:65].hex()}')
    print(f'payload[65]    type_byte : 0x{p[65]:02x}')
    print(f'payload[66:98] nonce1    : {p[66:98].hex()[:20]}...')
    amount = int.from_bytes(p[98:106], 'little')
    print(f'payload[98:106] amount   : {amount} (raw: {p[98:106].hex()})')
    print(f'payload[106:]  nonce2    : {p[106:138].hex()[:20]}...')
    print(f'[184] OP_ENDIF : 0x{b[184]:02x}')
    print()

manual = get_script('7de5a849a2ad9568b9d91dfc7f6afe387cea983af5bc6022b6068768899fae7d')
decode_script(manual, 'MANUAL MINT (credited)')

chain = get_script('2484d9a1f90478c1f19efb15840fa3a5a8ffd9d255e2efd2323d73322a5b836f')
decode_script(chain, 'CHAIN MINT (failed, type=0x03)')

# 差异汇总
print('=== 差异对比 ===')
fields = [
    ('push32',    slice(0,1)),
    ('xonly',     slice(1,33)),
    ('CHECKSIG',  slice(33,34)),
    ('OP_0',      slice(34,35)),
    ('OP_IF',     slice(35,36)),
    ('push5',     slice(36,37)),
    ('tag',       slice(37,42)),
    ('push1',     slice(42,43)),
    ('ver',       slice(43,44)),
    ('PDATA1',    slice(44,45)),
    ('plen',      slice(45,46)),
    ('payload_op',slice(46,47)),
    ('asset_id',  slice(47,79)),
    ('etch_txid', slice(79,111)),
    ('type_byte', slice(111,112)),
    ('amount',    slice(144,152)),
    ('ENDIF',     slice(184,185)),
]
for name, sl in fields:
    m, c = manual[sl], chain[sl]
    status = '✓' if m == c else '✗ DIFF'
    if m != c:
        print(f'{name:12s}: manual={m.hex()} chain={c.hex()}  {status}')
    else:
        print(f'{name:12s}: {m.hex()}  {status}')
