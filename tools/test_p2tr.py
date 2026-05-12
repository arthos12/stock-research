from bitcoinutils.setup import setup
from bitcoinutils.keys import PublicKey
from bitcoinutils.utils import tagged_hash
setup('mainnet')

NUMS_HEX = '50929b74c1a04954b78b4b6035e97a5e078a5a0f28ec96d547bfee9ace803ac0'
script_hex = '20c5faec5930bf527be4f691cd162fd128b029913fa3d6e37766f7da389aa42bf4ac006305544143495401014c8a28c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83c2542e7fbaa8c0c9fa632d8720ebf0ba602f9cda8a4c4b1e5ca5d9e41acc406702b8ff7297cfee3a6a2fb1b635723b5ad89ff1525686753830bf3d04206c2af3d064000000000000003e70a4bb871d28a5059f543f8060b045d1e76e5e645b1f98e435fe9346a221cd68'
script_bytes = bytes.fromhex(script_hex)

# BIP341 TapLeaf: tagged_hash('TapLeaf', 0xc0 || compact_size(len) || script)
tapleaf_data = bytes([0xc0]) + bytes([len(script_bytes)]) + script_bytes
tapleaf_hash = tagged_hash(tapleaf_data, 'TapLeaf')
print('TapLeaf hash:', tapleaf_hash.hex())
print('script len:', len(script_bytes))

nums_pub = PublicKey('02' + NUMS_HEX)
p2tr_addr = nums_pub.get_taproot_address(scripts=tapleaf_hash)
print('derived P2TR:', p2tr_addr.to_string())
print('expected    : bc1pl9thzsw0f88uv748psccs3kzd64g40ckecjzsgw7ddcnfelzn4xq0jnfen')
print('match:', p2tr_addr.to_string() == 'bc1pl9thzsw0f88uv748psccs3kzd64g40ckecjzsgw7ddcnfelzn4xq0jnfen')
