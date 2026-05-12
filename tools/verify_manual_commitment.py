#!/usr/bin/env python3
"""验证手动 mint 的 Pedersen 承诺是否满足 C = 100*H + blinding*G"""
import sys, io, hashlib, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

from ecdsa import SECP256k1
from ecdsa.ellipticcurve import INFINITY, Point

CURVE = SECP256k1.curve
G     = SECP256k1.generator
ORDER = SECP256k1.order
P_MOD = CURVE.p()

def derive_H():
    seed = hashlib.sha256(b"tacit-generator-H-v1").digest()
    for counter in range(256):
        x_bytes = hashlib.sha256(seed + bytes([counter])).digest()
        x_int   = int.from_bytes(x_bytes, 'big')
        if x_int == 0 or x_int >= P_MOD:
            continue
        y2 = (pow(x_int, 3, P_MOD) + 7) % P_MOD
        if pow(y2, (P_MOD - 1) // 2, P_MOD) != 1:
            continue
        y = pow(y2, (P_MOD + 1) // 4, P_MOD)
        if y % 2 != 0:
            y = P_MOD - y
        H = Point(CURVE, x_int, y)
        if H != INFINITY:
            return H
    raise ValueError("Could not derive H")

H = derive_H()

def point_from_compressed(b33: bytes):
    prefix = b33[0]
    x_int  = int.from_bytes(b33[1:], 'big')
    y2     = (pow(x_int, 3, P_MOD) + 7) % P_MOD
    y      = pow(y2, (P_MOD + 1) // 4, P_MOD)
    if (y % 2 == 0) != (prefix == 0x02):
        y = P_MOD - y
    return Point(CURVE, x_int, y)

# 拉取手动 mint 的 witness script
MANUAL_REVEAL = '7de5a849a2ad9568b9d91dfc7f6afe387cea983af5bc6022b6068768899fae7d'
tx = requests.get(f'https://mempool.space/api/tx/{MANUAL_REVEAL}',
                  proxies=proxies, verify=False, timeout=15).json()

b = bytes.fromhex(tx['vin'][0]['witness'][1])
p = b[46:184]  # payload 138 bytes

print(f'=== Manual mint payload ===')
print(f'[0]     op          : 0x{p[0]:02x}')
print(f'[1:33]  asset_id    : {p[1:33].hex()}')
print(f'[33:65] etch_txid   : {p[33:65].hex()}')
print(f'[65:98] commitment  : {p[65:98].hex()}  (prefix=0x{p[65]:02x})')
print(f'[98:106] amount     : {int.from_bytes(p[98:106],"little")} FAIR')
print(f'[106:138] blinding  : {p[106:138].hex()}')
print()

# 验证 Pedersen 承诺
commitment = p[65:98]   # 33 bytes
amount     = int.from_bytes(p[98:106], 'little')
blinding   = int.from_bytes(p[106:138], 'big')

print(f'amount = {amount}')
print(f'blinding (big-endian) = {blinding:064x}')
print(f'blinding valid (0 < b < order): {0 < blinding < ORDER}')
print()

# 计算期望的承诺
C_expected = H * amount + G * blinding
x_e = C_expected.x()
y_e = C_expected.y()
C_exp_bytes = bytes([0x02 if y_e % 2 == 0 else 0x03]) + x_e.to_bytes(32, 'big')

print(f'Expected commitment : {C_exp_bytes.hex()}')
print(f'Script commitment   : {commitment.hex()}')
print(f'MATCH: {C_exp_bytes == commitment}')

if C_exp_bytes != commitment:
    # 尝试 little-endian blinding
    blinding_le = int.from_bytes(p[106:138], 'little')
    C2 = H * amount + G * blinding_le
    x2, y2v = C2.x(), C2.y()
    C2_bytes = bytes([0x02 if y2v % 2 == 0 else 0x03]) + x2.to_bytes(32, 'big')
    print(f'Try LE blinding: {C2_bytes == commitment}')
