#!/usr/bin/env python3
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

script_hex = '20b0649eb23e3a98ba6acce4b4c6336e34e7ae199ee38061ce5192984e469b73eeac006305544143495401014c5c27044641495200406f400100000000640000000000000000000000000000003b0062616679626569636c6c37346a3764327669353379326f7976646a7061666270766572707236636e7566326e756b767a6a7a377a756d796e616a6968'

b = bytes.fromhex(script_hex)
print(f'Script length: {len(b)} bytes')
print()

plen = b[45]
payload = b[46:46+plen]
print(f'=== Payload ({len(payload)} bytes) ===')
print(f'full hex: {payload.hex()}')
print()

p = payload
op = p[0]
print(f'[0]      op         : 0x{op:02x}  (0x27=ETCH, 0x28=MINT, 0x29=TRANSFER)')

ticker_len = p[1]
print(f'[1]      ticker_len : {ticker_len}')

ticker = p[2:2+ticker_len].decode('ascii')
print(f'[2:{2+ticker_len}]    ticker     : {ticker}')

pos = 2 + ticker_len
flags = p[pos]
print(f'[{pos}]      flags      : 0x{flags:02x}')
pos += 1

cap = int.from_bytes(p[pos:pos+8], 'little')
print(f'[{pos}:{pos+8}]  cap        : {cap:,} FAIR')
pos += 8

amt_per_mint = int.from_bytes(p[pos:pos+8], 'little')
print(f'[{pos}:{pos+8}]  amt/mint   : {amt_per_mint} FAIR')
pos += 8

field3 = int.from_bytes(p[pos:pos+8], 'little')
print(f'[{pos}:{pos+8}]  field3     : {field3}')
pos += 8

ipfs_len = int.from_bytes(p[pos:pos+2], 'little')
print(f'[{pos}:{pos+2}]   ipfs_len   : {ipfs_len}')
pos += 2

ipfs_cid = p[pos:pos+ipfs_len].decode('ascii', errors='replace')
print(f'[{pos}:...]  ipfs_cid   : {ipfs_cid}')
print()

# 验证我们使用的参数
print('=== 参数对比 ===')
print(f'  ETCH cap          : {cap:,} FAIR')
print(f'  ETCH amt_per_mint : {amt_per_mint} FAIR')
print(f'  我们的 MINT_AMOUNT : 100 FAIR')
print(f'  match: {amt_per_mint == 100}')
print()
print(f'  ETCH ticker : {ticker}')
print(f'  ETCH flags  : 0x{flags:02x}  (bit0=mintable? bit1=transferable?)')
print()

# ETCH txid byte order 验证
ETCH_TXID_DISPLAY = 'c2542e7fbaa8c0c9fa632d8720ebf0ba602f9cda8a4c4b1e5ca5d9e41acc4067'
etch_be = bytes.fromhex(ETCH_TXID_DISPLAY)
etch_le = etch_be[::-1]
print(f'etch_txid (display/BE): {etch_be.hex()}')
print(f'etch_txid (internal/LE reversed): {etch_le.hex()}')
print()
print('NOTE: 我们在 mint 脚本中用的是哪个字节序？')
print('  -> ETCH_TXID = display format，直接 bytes.fromhex 得到 BE 字节')
print('  -> 如果协议期望 LE（链内存储格式），则需要 [::-1]')
