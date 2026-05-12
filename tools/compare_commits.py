#!/usr/bin/env python3
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

def get_tx(txid):
    return requests.get(f'https://mempool.space/api/tx/{txid}',
                        proxies=proxies, verify=False, timeout=15).json()

def describe_tx(txid, label):
    tx = get_tx(txid)
    print(f'=== {label} ===')
    print(f'txid: {txid}')
    print(f'inputs: {len(tx["vin"])}')
    for i, vin in enumerate(tx['vin']):
        script_type = vin.get('prevout', {}).get('scriptpubkey_type', '?')
        val = vin.get('prevout', {}).get('value', '?')
        print(f'  in[{i}]: {val} sats  type={script_type}')
    print(f'outputs: {len(tx["vout"])}')
    for i, vout in enumerate(tx['vout']):
        print(f'  out[{i}]: {vout["value"]} sats  type={vout["scriptpubkey_type"]}  addr={vout.get("scriptpubkey_address","?")}')
    print()

# 手动 mint 1 的 reveal txid: 7de5a849...
# 从 reveal 的输入找到 commit txid
reveal_manual = get_tx('7de5a849a2ad9568b9d91dfc7f6afe387cea983af5bc6022b6068768899fae7d')
commit_manual_txid = reveal_manual['vin'][0]['txid']
commit_manual_vout = reveal_manual['vin'][0]['vout']
print(f'Manual commit txid: {commit_manual_txid}  vout={commit_manual_vout}')
describe_tx(commit_manual_txid, 'MANUAL COMMIT TX')

# 我们的链式 mint commit
describe_tx('1ca97a4944e8e8d2e477ab39e54e3b441a34bcaaedcbe956ef51c4ab4dc32613', 'CHAIN COMMIT TX')

# 对比 reveal 输出
print('=== REVEAL 输出对比 ===')
reveal_chain = get_tx('2484d9a1f90478c1f19efb15840fa3a5a8ffd9d255e2efd2323d73322a5b836f')
print(f'Manual reveal output: {reveal_manual["vout"][0]["value"]} sats  type={reveal_manual["vout"][0]["scriptpubkey_type"]}')
print(f'Chain  reveal output: {reveal_chain["vout"][0]["value"]} sats  type={reveal_chain["vout"][0]["scriptpubkey_type"]}')
