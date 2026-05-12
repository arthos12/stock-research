# -*- coding: latin-1 -*-\r\n#!/usr/bin/env python3
"""
tacit.finance FAIR 链式 Mint �?钱包3
流程: commit_1 -> reveal_1 -> commit_2 -> reveal_2 -> ...
每对 commit/reveal 的找�?UTXO 串联成链�?
DRY_RUN=True: 只计算、不广播
DRY_RUN=False: 实际广播（需用户明确同意�?"""
import sys, io, os, secrets, time, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests, urllib3
urllib3.disable_warnings()
from dotenv import load_dotenv
from bitcoinutils.setup import setup
from bitcoinutils.keys import PrivateKey, PublicKey
from bitcoinutils.transactions import Transaction, TxInput, TxOutput, TxWitnessInput
from bitcoinutils.utils import tagged_hash
from bitcoinutils.script import Script
from ecdsa import SECP256k1
from ecdsa.ellipticcurve import INFINITY, Point as EcPoint

# ── 配置 ──────────────────────────────────────────────
ENV_FILE    = r"D:\project\.env\tacit_wallet3.env"
WALLET_ADDR = 'bc1q3mmj3ssgm4dfwen2uyylhmgknfjvvpue2pnjrt'

ASSET_ID    = 'c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83'
ETCH_TXID   = 'c2542e7fbaa8c0c9fa632d8720ebf0ba602f9cda8a4c4b1e5ca5d9e41acc4067'
MINT_AMOUNT = 100

NUMS_KEY    = '50929b74c1a04954b78b4b6035e97a5e078a5a0f28ec96d547bfee9ace803ac0'
COMMIT_VAL  = 1666
TOKEN_VAL   = 546
FEE_RATE    = 4.5        # sat/vB

MINT_COUNT  = 4
DRY_RUN     = False      # 改为 False 才会广播

proxies = {'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}

# ── 加载密钥 ────────────────────────────────────────
setup('mainnet')
load_dotenv(ENV_FILE)
priv_hex = os.environ.get('TACIT_PRIV_HEX', '')
if not priv_hex:
    print('[X] TACIT_PRIV_HEX 未找�?); sys.exit(1)

priv         = PrivateKey(secret_exponent=int(priv_hex, 16))
pub          = priv.get_public_key()
addr_p2wpkh  = pub.get_segwit_address()
addr_p2pkh   = pub.get_address()
xonly_pubkey = pub.to_hex()[2:]

assert addr_p2wpkh.to_string() == WALLET_ADDR, \
    f'地址不符: {addr_p2wpkh.to_string()}'
print(f'[*] 钱包3 私钥/地址校验通过')
print(f'[*] x-only pubkey: {xonly_pubkey[:16]}...')

nums_pub = PublicKey('02' + NUMS_KEY)


# ── Pedersen 承诺 ────────────────────────────────────
_EC_CURVE = SECP256k1.curve
_EC_G     = SECP256k1.generator
_EC_ORDER = SECP256k1.order
_EC_P     = _EC_CURVE.p()

def _derive_H():
    """H = NUMS generator, tacit 协议固定: sha256('tacit-generator-H-v1') try-and-increment"""
    seed = hashlib.sha256(b"tacit-generator-H-v1").digest()
    for ctr in range(256):
        x = int.from_bytes(hashlib.sha256(seed + bytes([ctr])).digest(), 'big')
        if x == 0 or x >= _EC_P:
            continue
        y2 = (pow(x, 3, _EC_P) + 7) % _EC_P
        if pow(y2, (_EC_P - 1) // 2, _EC_P) != 1:
            continue
        y = pow(y2, (_EC_P + 1) // 4, _EC_P)
        if y % 2 != 0:
            y = _EC_P - y
        H = EcPoint(_EC_CURVE, x, y)
        if H != INFINITY:
            return H
    raise RuntimeError("derive_H failed")

_H = _derive_H()

def pedersen_commit(amount: int, blinding: int) -> bytes:
    """返回 33 字节压缩 Pedersen �? C = amount*H + blinding*G"""
    C = _H * (amount % _EC_ORDER) + _EC_G * (blinding % _EC_ORDER)
    x, y = C.x(), C.y()
    return bytes([0x02 if y % 2 == 0 else 0x03]) + x.to_bytes(32, 'big')


# ── 工具函数 ─────────────────────────────────────────

def build_tacit_script() -> bytes:
    xonly    = bytes.fromhex(xonly_pubkey)
    asset    = bytes.fromhex(ASSET_ID)
    etch     = bytes.fromhex(ETCH_TXID)
    # 正确�?Pedersen 承诺: commitment = MINT_AMOUNT*H + blinding*G
    blinding    = secrets.randbelow(_EC_ORDER - 1) + 1   # in (0, order)
    commitment  = pedersen_commit(MINT_AMOUNT, blinding)  # 33 bytes
    blinding_be = blinding.to_bytes(32, 'big')
    amount_le   = MINT_AMOUNT.to_bytes(8, 'little')

    payload = bytes([0x28]) + asset + etch + commitment + amount_le + blinding_be
    assert len(payload) == 138

    script = (
        bytes([0x20]) + xonly +
        bytes([0xac, 0x00, 0x63, 0x05]) + b'TACIT' +
        bytes([0x01, 0x01, 0x4c, 0x8a]) + payload +
        bytes([0x68])
    )
    assert len(script) == 185
    return script


def script_to_p2tr(tacit_script: bytes):
    tapleaf_data = bytes([0xc0, len(tacit_script)]) + tacit_script
    tapleaf_hash = tagged_hash(tapleaf_data, 'TapLeaf')
    p2tr_addr    = nums_pub.get_taproot_address(scripts=tapleaf_hash)
    return p2tr_addr, tapleaf_hash


def estimate_commit_vsize():
    base = 4 + 1 + 41 + 1 + 43 + 31 + 4
    wit  = 2 + 109
    return (base * 3 + (base + wit)) // 4 + 1


def estimate_reveal_vsize():
    base = 4 + 1 + 41 + 1 + 31 + 4
    wit  = 2 + (1 + 64) + (1 + 185) + (1 + 33)
    return (base * 3 + (base + wit)) // 4 + 1


def local_wtxid(raw_hex: str) -> str:
    """�?sha256 of full serialization（segwit 下是 wtxid，仅用于干跑链接�?""
    raw = bytes.fromhex(raw_hex)
    return hashlib.sha256(hashlib.sha256(raw).digest()).digest()[::-1].hex()


def broadcast(raw_hex: str) -> str:
    endpoints = [
        'https://blockstream.info/api/tx',
        'https://mempool.space/api/tx',
    ]
    last_err = None
    for url in endpoints:
        try:
            resp = requests.post(url, data=raw_hex, proxies=proxies, verify=False, timeout=20)
            if resp.status_code == 200:
                return resp.text.strip()
            last_err = f'{url} {resp.status_code}: {resp.text[:200]}'
        except Exception as e:
            last_err = f'{url} error: {e}'
    raise RuntimeError(f'广播失败: {last_err}')


def build_commit_tx(input_txid, input_vout, input_val, p2tr_addr):
    fee    = int(estimate_commit_vsize() * FEE_RATE) + 1
    change = input_val - COMMIT_VAL - fee
    assert change > 546, f'找零 {change} sats 太少（输�?{input_val}�?

    txin = TxInput(input_txid, input_vout)
    outs = [
        TxOutput(COMMIT_VAL, p2tr_addr.to_script_pub_key()),
        TxOutput(change,     addr_p2wpkh.to_script_pub_key()),
    ]
    tx  = Transaction([txin], outs, has_segwit=True)
    sig = priv.sign_segwit_input(tx, 0, addr_p2pkh.to_script_pub_key(), input_val)
    tx.set_witness(0, TxWitnessInput([sig, pub.to_hex()]))
    return tx, change


def build_reveal_tx(commit_txid: str, tacit_script: bytes, p2tr_addr, tapleaf_hash: bytes):
    txin = TxInput(commit_txid, 0)
    outs = [TxOutput(TOKEN_VAL, addr_p2wpkh.to_script_pub_key())]
    tx   = Transaction([txin], outs, has_segwit=True)

    tapleaf_script_obj = Script.from_raw(tacit_script.hex())
    sig = priv.sign_taproot_input(
        tx, 0,
        utxo_scripts=[p2tr_addr.to_script_pub_key()],
        amounts=[COMMIT_VAL],
        script_path=True,
        tapleaf_script=tapleaf_script_obj,
        tapleaf_scripts=tapleaf_hash,
        tweak=False,
    )
    parity        = 0x01 if p2tr_addr.is_odd() else 0x00
    control_block = bytes([0xc0 | parity]) + bytes.fromhex(NUMS_KEY)
    tx.set_witness(0, TxWitnessInput([sig, tacit_script.hex(), control_block.hex()]))
    return tx


# ── 主流�?──────────────────────────────────────────
def main():
    r     = requests.get(
        f'https://blockstream.info/api/address/{WALLET_ADDR}/utxo',
        proxies=proxies, verify=False, timeout=15
    )
    utxos = [u for u in r.json()
             if u['value'] > 546 and u.get('status', {}).get('confirmed')]
    if not utxos:
        print('[X] 无可用已确认 UTXO�?546 sats�?); sys.exit(1)

    utxos.sort(key=lambda u: u['value'], reverse=True)
    seed = utxos[0]

    commit_fee = int(estimate_commit_vsize() * FEE_RATE) + 1
    reveal_fee = COMMIT_VAL - TOKEN_VAL
    cost_per   = COMMIT_VAL + commit_fee
    total_cost = cost_per * MINT_COUNT

    print(f'\n[*] 可用 UTXO: {len(utxos)} 个，选用最�? {seed["value"]} sats')
    print(f'[*] 费率: {FEE_RATE} sat/vB')
    print(f'[*] commit vsize: ~{estimate_commit_vsize()} vB  fee: {commit_fee} sats')
    print(f'[*] reveal vsize: ~{estimate_reveal_vsize()} vB  fee: {reveal_fee} sats')
    print(f'[*] 每笔 mint 总扣�? {cost_per} sats')
    print(f'[*] {MINT_COUNT} �?mint 总成�? {total_cost} sats  余量: {seed["value"] >= total_cost + 546}')
    print()

    cur_txid = seed['txid']
    cur_vout = seed['vout']
    cur_val  = seed['value']

    for i in range(MINT_COUNT):
        tacit_script            = build_tacit_script()
        p2tr_addr, tapleaf_hash = script_to_p2tr(tacit_script)

        tx_commit, change = build_commit_tx(cur_txid, cur_vout, cur_val, p2tr_addr)
        raw_commit        = tx_commit.serialize()

        print(f'[Mint {i+1}/{MINT_COUNT}]')
        print(f'  commit size : {len(raw_commit)//2} bytes | 找零: {change} sats')

        if DRY_RUN:
            # 干跑：用 commit raw hex 的哈希做占位 txid（不是真�?txid，但非全零，库可正常处理�?            placeholder_txid = local_wtxid(raw_commit)
            tx_reveal  = build_reveal_tx(placeholder_txid, tacit_script, p2tr_addr, tapleaf_hash)
            raw_reveal = tx_reveal.serialize()
            print(f'  reveal size : {len(raw_reveal)//2} bytes')
            print(f'  [DRY RUN] 未广�?)
            cur_txid = placeholder_txid
        else:
            # 广播 commit，拿 API 返回的真�?txid
            actual_commit_txid = broadcast(raw_commit)
            print(f'  [+] commit: {actual_commit_txid}')

            # 等待节点传播
            time.sleep(3)

            # 用真�?commit txid 构造并广播 reveal
            tx_reveal  = build_reveal_tx(actual_commit_txid, tacit_script, p2tr_addr, tapleaf_hash)
            raw_reveal = tx_reveal.serialize()

            # 保存 reveal raw hex，防止广播失败导�?1666 sats 锁死
            backup_path = rf'D:\project\reveal_backup_mint{i+1}.hex'
            with open(backup_path, 'w') as f:
                f.write(f'commit_txid={actual_commit_txid}\n')
                f.write(f'reveal_raw={raw_reveal}\n')

            actual_reveal_txid = broadcast(raw_reveal)
            print(f'  [+] reveal: {actual_reveal_txid}')

            cur_txid = actual_commit_txid  # 下一�?commit 用本笔找�?vout=1

        cur_vout = 1
        cur_val  = change
        print()

    if DRY_RUN:
        print('[DRY RUN] 全部构造完成，未广播。确认后�?DRY_RUN 改为 False 重新运行�?)
    else:
        print(f'[+] {MINT_COUNT} �?mint 全部广播完成�?)


if __name__ == '__main__':
    main()
