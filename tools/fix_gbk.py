import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('D:\\project\\chain_mint_w3.py', 'rb') as f:
    data = f.read()

# Decode as GBK since the Chinese chars were originally GBK
text = data.decode('gbk', errors='replace')

# Fix known broken strings
replacements = {
    'TACIT_PRIV_HEX \xb4\xf2\xb5\xbd': 'TACIT_PRIV_HEX 未找到',
}

# Actually, just write as-is after gbk decode
with open('D:\\project\\chain_mint_w3_fixed2.py', 'w', encoding='utf-8') as f:
    f.write(text)

print('Done')
print(text[:500])
