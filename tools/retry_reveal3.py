#!/usr/bin/env python3
import sys, io, requests, urllib3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
urllib3.disable_warnings()
proxies = {'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}

lines = open(r'D:\project\reveal_backup_mint3.hex').read().strip().split('\n')
commit_txid = lines[0].split('=', 1)[1]
raw_reveal  = lines[1].split('=', 1)[1]

# 查 commit 链状态
for txid, label in [
    ('278f698a1e3913f74d527a6ddabff2f825cb223e927af93ff2de678e1aee0475', 'commit_1'),
    ('401b3c2806416ead73a633a2f203b80610215e711f276ea7767e93c8579198bb', 'reveal_1'),
    ('dcbd64b8cfe43b5b5fa602ef787d40e9d0c733500c9135674224e3644e9377c6', 'commit_2'),
    ('cbd87574d1fabc0175856a529ab573a244b820fa6d89331bd80607265a64730d', 'reveal_2'),
    ('7daf4bdd68a9896739744d1b89067a662d4a3aed012396baf0652e875812fbea', 'commit_3'),
]:
    st = requests.get(f'https://blockstream.info/api/tx/{txid}/status',
                      proxies=proxies, verify=False, timeout=10).json()
    conf = st.get('confirmed', False)
    blk  = st.get('block_height', '-')
    print(f'{label}: confirmed={conf} block={blk}')

print()
# 换 mempool.space 广播
resp = requests.post('https://mempool.space/api/tx', data=raw_reveal,
                     proxies=proxies, verify=False, timeout=20)
print(f'mempool.space: {resp.status_code} {resp.text[:300]}')
