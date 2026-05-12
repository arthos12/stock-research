#!/usr/bin/env python3
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

ETCH_TXID = 'c2542e7fbaa8c0c9fa632d8720ebf0ba602f9cda8a4c4b1e5ca5d9e41acc4067'

tx = requests.get(f'https://mempool.space/api/tx/{ETCH_TXID}',
                  proxies=proxies, verify=False, timeout=15).json()

print(f'=== ETCH TX: {ETCH_TXID} ===')
print(f'confirmed block: {tx["status"].get("block_height")}')
print(f'inputs: {len(tx["vin"])}')
print(f'outputs: {len(tx["vout"])}')

# 提取 witness
vin0 = tx['vin'][0]
witness = vin0.get('witness', [])
print(f'\nwitness items: {len(witness)}')
for i, w in enumerate(witness):
    print(f'  [{i}] len={len(w)//2}B  hex={w[:40]}...')

# etch 脚本通常在 witness[1]
if len(witness) >= 2:
    script_hex = witness[1]
    b = bytes.fromhex(script_hex)
    print(f'\n=== Etch Script ({len(b)} bytes) ===')
    print(f'raw hex: {script_hex[:80]}...')

    # 找 TACIT 标签
    tacit_pos = b.find(b'TACIT')
    if tacit_pos == -1:
        print('未找到 TACIT 标签')
        # 尝试 witness[0]
        if len(witness) >= 1:
            b2 = bytes.fromhex(witness[0])
            tacit_pos2 = b2.find(b'TACIT')
            print(f'witness[0] TACIT pos: {tacit_pos2}')
    else:
        print(f'TACIT 标签位置: {tacit_pos}')
        # 定位 payload
        # 结构: push32+xonly(33) + CHECKSIG(1) + OP_0(1) + OP_IF(1) + push5(1) + TACIT(5) + push1(1) + ver(1) + PUSHDATA1(1) + plen(1) + payload
        # payload 从 b[46] 开始
        if len(b) >= 185:
            payload = b[46:184]
            print(f'\nPayload ({len(payload)} bytes):')
            print(f'  [0]     op        : 0x{payload[0]:02x}')
            print(f'  [1:33]  asset_id  : {payload[1:33].hex()}')
            print(f'  [33:65] etch_ref  : {payload[33:65].hex()}')
            print(f'  [65]    type_byte : 0x{payload[65]:02x}')

            if payload[0] == 0x27:  # T_PETCH
                # etch payload 格式不同于 mint
                # 尝试解析 etch 特有字段
                print(f'\n  (ETCH payload, op=0x27)')
                # 根据协议: etch 包含 cap, amount_per_mint 等
                # 尝试找 amount_per_mint（8 bytes LE）
                # payload: op(1) + asset_id(32) + nonce(32) + ticker_len(1) + ticker + fields...
                pos = 1
                print(f'  Scanning payload bytes:')
                for offset in range(0, min(len(payload), 50)):
                    print(f'    [{offset}]: 0x{payload[offset]:02x} = {payload[offset]}')
            elif payload[0] == 0x28:  # T_PMINT
                print(f'\n  (MINT payload, op=0x28) — 这是 mint tx 不是 etch tx')
                amount = int.from_bytes(payload[98:106], 'little')
                print(f'  amount: {amount}')
            else:
                print(f'\n  未知 op: 0x{payload[0]:02x}')
                print(f'  payload hex (前80B): {payload[:80].hex()}')
        else:
            print(f'script too short: {len(b)} bytes')
            print(f'full hex: {script_hex}')
