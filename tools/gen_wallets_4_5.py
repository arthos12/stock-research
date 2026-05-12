#!/usr/bin/env python3
"""
生成钱包4和5 — 全新 BIP39 助记词 + m/84'/0'/0'/0/0 P2WPKH
仅输出地址到控制台；私钥和助记词只写入 env 文件，不在终端显示。
"""
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from bip_utils import (
    Bip39MnemonicGenerator, Bip39SeedGenerator, Bip39WordsNum,
    Bip84, Bip84Coins, Bip44Changes
)

ENV_DIR = r"D:\project\.env"

def generate_wallet(index: int):
    mnemonic_obj = Bip39MnemonicGenerator().FromWordsNumber(Bip39WordsNum.WORDS_NUM_12)
    mnemonic     = str(mnemonic_obj)

    seed_bytes = Bip39SeedGenerator(mnemonic_obj).Generate()

    bip84_master = Bip84.FromSeed(seed_bytes, Bip84Coins.BITCOIN)
    account      = bip84_master.Purpose().Coin().Account(0)
    change_chain = account.Change(Bip44Changes.CHAIN_EXT)
    addr_key     = change_chain.AddressIndex(0)

    priv_hex = addr_key.PrivateKey().Raw().ToHex()
    pub_hex  = addr_key.PublicKey().RawCompressed().ToHex()
    address  = addr_key.PublicKey().ToAddress()

    env_path = os.path.join(ENV_DIR, f"tacit_wallet{index}.env")
    with open(env_path, 'w', encoding='utf-8') as f:
        f.write(f"TACIT_MNEMONIC={mnemonic}\n")
        f.write(f"TACIT_ADDRESS={address}\n")
        f.write(f"TACIT_PRIV_HEX={priv_hex}\n")
        f.write(f"TACIT_PUB_HEX={pub_hex}\n")
        f.write(f"TACIT_DERIVATION=m/84'/0'/0'/0/0\n")
        f.write(f"TACIT_NETWORK=mainnet\n")

    return address

os.makedirs(ENV_DIR, exist_ok=True)

addr4 = generate_wallet(4)
addr5 = generate_wallet(5)

print(f"[+] 钱包4 地址: {addr4}")
print(f"[+] 钱包5 地址: {addr5}")
print(f"[*] env 文件已写入 {ENV_DIR}")
print(f"[*] 私钥和助记词已保存至文件，未在终端显示")
