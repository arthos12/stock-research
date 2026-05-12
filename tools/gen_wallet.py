import sys, io, secrets, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from bip_utils import (
    Bip39MnemonicGenerator, Bip39SeedGenerator, Bip39WordsNum,
    Bip86, Bip86Coins, Bip44Changes
)

# 生成 12 词助记词
mnemonic = Bip39MnemonicGenerator().FromWordsNumber(Bip39WordsNum.WORDS_NUM_12)
seed = Bip39SeedGenerator(mnemonic).Generate()

# BIP86 (Taproot P2TR) — m/86'/0'/0'/0/0
bip86_ctx = Bip86.FromSeed(seed, Bip86Coins.BITCOIN)
account   = bip86_ctx.Purpose().Coin().Account(0)
chain     = account.Change(Bip44Changes.CHAIN_EXT)
key0      = chain.AddressIndex(0)

address  = key0.PublicKey().ToAddress()
priv_hex = key0.PrivateKey().Raw().ToHex()
pub_hex  = key0.PublicKey().RawCompressed().ToHex()

# 写入 .env 文件（不输出到聊天）
env_lines = [
    "# tacit.finance FAIR mint 钱包",
    f"TACIT_MNEMONIC={mnemonic}",
    f"TACIT_ADDRESS={address}",
    f"TACIT_PRIV_HEX={priv_hex}",
    f"TACIT_PUB_HEX={pub_hex}",
    f"TACIT_DERIVATION=m/86'/0'/0'/0/0",
    f"TACIT_NETWORK=mainnet",
]
import sys as _sys
outfile = _sys.argv[1] if len(_sys.argv) > 1 else "D:/project/tacit_wallet.env"
with open(outfile, "w", encoding="utf-8") as f:
    f.write("\n".join(env_lines) + "\n")

print(f"钱包已生成，写入 {outfile}")
print(f"Bitcoin Taproot 地址: {address}")
print("助记词/私钥已写入文件，未在此处显示")
