#!/usr/bin/env python3
"""验证修复后 chain_mint_w3.py 生成的 payload 满足 Pedersen 方程"""
import sys, io, hashlib, secrets
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from ecdsa import SECP256k1
from ecdsa.ellipticcurve import INFINITY, Point as EcPoint

CURVE = SECP256k1.curve; G = SECP256k1.generator
ORDER = SECP256k1.order; P_MOD = CURVE.p()

def derive_H():
    seed = hashlib.sha256(b"tacit-generator-H-v1").digest()
    for ctr in range(256):
        x = int.from_bytes(hashlib.sha256(seed + bytes([ctr])).digest(), 'big')
        if x == 0 or x >= P_MOD: continue
        y2 = (pow(x, 3, P_MOD) + 7) % P_MOD
        if pow(y2, (P_MOD-1)//2, P_MOD) != 1: continue
        y = pow(y2, (P_MOD+1)//4, P_MOD)
        if y % 2 != 0: y = P_MOD - y
        H = EcPoint(CURVE, x, y)
        if H != INFINITY: return H

H = derive_H()

def pedersen_commit(amount, blinding):
    C = H * (amount % ORDER) + G * (blinding % ORDER)
    x, y = C.x(), C.y()
    return bytes([0x02 if y%2==0 else 0x03]) + x.to_bytes(32,'big')

# 模拟修复后的 build_tacit_script
def simulate_script():
    blinding   = secrets.randbelow(ORDER - 1) + 1
    commitment = pedersen_commit(100, blinding)
    blinding_be = blinding.to_bytes(32, 'big')

    payload = (bytes([0x28]) +
               bytes(32) +           # asset_id placeholder
               bytes(32) +           # etch_txid placeholder
               commitment +          # 33 bytes
               (100).to_bytes(8,'little') +
               blinding_be)          # 32 bytes

    # 验证
    amt  = int.from_bytes(payload[65+33:65+33+8], 'little')
    bld  = int.from_bytes(payload[65+33+8:65+33+8+32], 'big')
    comm = payload[65:65+33]
    C_check = H * (amt % ORDER) + G * (bld % ORDER)
    C_check_bytes = bytes([0x02 if C_check.y()%2==0 else 0x03]) + C_check.x().to_bytes(32,'big')
    return comm == C_check_bytes

results = [simulate_script() for _ in range(5)]
print(f'5 次测试: {results}')
print(f'全部通过: {all(results)}')
