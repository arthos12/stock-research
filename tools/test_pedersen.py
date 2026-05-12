#!/usr/bin/env python3
"""
验证 Pedersen 承诺实现是否正确
C = amount·H + blinding·G
H: NUMS generator from sha256("tacit-generator-H-v1")
"""
import sys, io, hashlib, secrets
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from ecdsa import SECP256k1
from ecdsa.ellipticcurve import INFINITY

CURVE  = SECP256k1.curve
G      = SECP256k1.generator
ORDER  = SECP256k1.order
P_MOD  = CURVE.p()

def derive_H():
    """Reproduce tacit's deriveH(): try-and-increment from sha256('tacit-generator-H-v1')"""
    seed = hashlib.sha256(b"tacit-generator-H-v1").digest()
    for counter in range(256):
        x_bytes = hashlib.sha256(seed + bytes([counter])).digest()
        x_int   = int.from_bytes(x_bytes, 'big')
        if x_int == 0 or x_int >= P_MOD:
            continue
        # secp256k1: y^2 = x^3 + 7 mod p
        y2 = (pow(x_int, 3, P_MOD) + 7) % P_MOD
        if pow(y2, (P_MOD - 1) // 2, P_MOD) != 1:
            continue  # not on curve
        y = pow(y2, (P_MOD + 1) // 4, P_MOD)
        # tacit 用 0x02 前缀 (even y)
        if y % 2 != 0:
            y = P_MOD - y
        from ecdsa.ellipticcurve import Point
        H = Point(CURVE, x_int, y)
        if H == INFINITY:
            continue
        print(f'[H] counter={counter}')
        print(f'[H] x = {x_int.to_bytes(32,"big").hex()}')
        print(f'[H] y = {y.to_bytes(32,"big").hex()} (even)')
        return H
    raise ValueError("Could not derive H")

H = derive_H()

def pedersen_commit(amount: int, blinding: int) -> bytes:
    """Returns 33-byte compressed Pedersen commitment point"""
    a = amount  % ORDER
    r = blinding % ORDER
    C = H * a + G * r
    x = C.x()
    y = C.y()
    prefix = 0x02 if y % 2 == 0 else 0x03
    return bytes([prefix]) + x.to_bytes(32, 'big')

# 测试：随机 blinding
blinding_int = secrets.randbits(256) % (ORDER - 1) + 1  # in (0, order)
blinding_bytes = blinding_int.to_bytes(32, 'big')
C = pedersen_commit(100, blinding_int)

print(f'\nblinding = {blinding_bytes.hex()}')
print(f'commitment = {C.hex()} ({len(C)} bytes)')
print(f'  prefix  : 0x{C[0]:02x}')
print(f'  x-coord : {C[1:].hex()}')

# 验证: C = 100*H + blinding*G
C_verify = H * 100 + G * blinding_int
x_v = C_verify.x()
y_v = C_verify.y()
C_verify_compressed = bytes([0x02 if y_v % 2 == 0 else 0x03]) + x_v.to_bytes(32, 'big')
print(f'\n验证 C == 100*H + blinding*G: {C == C_verify_compressed}')

# 演示 payload 构造
ASSET_ID  = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'
ETCH_TXID = 'c2542e7fbaa8c0c9fa632d8720ebf0ba602f9cda8a4c4b1e5ca5d9e41acc4067'
amount = 100

payload = (
    bytes([0x28]) +
    bytes.fromhex(ASSET_ID) +
    bytes.fromhex(ETCH_TXID) +
    C +                                   # 33 bytes Pedersen commitment
    amount.to_bytes(8, 'little') +        # 8 bytes amount LE
    blinding_bytes                        # 32 bytes blinding scalar
)
print(f'\npayload len: {len(payload)} (expected 138)')
assert len(payload) == 138
print('[OK] payload length correct')
print(f'payload[65] (commitment prefix): 0x{payload[65]:02x}  (was "type_byte")')
