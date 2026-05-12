import sys

with open('D:\project\chain_mint_w3.py', 'rb') as f:
    data = f.read()

try:
    text = data.decode('utf-8')
    print('原UTF-8解码成功')
except UnicodeDecodeError as e:
    print(f'解码错误: {e}')
    # 先尝试用gbk等编解码
    text = data.decode('utf-8', errors='replace')
    print('使用替换模式解码')

# 统计非ASCII字符
for i, ch in enumerate(text):
    if ord(ch) > 127:
        print(f'位置{i}: U+{ord(ch):04X} = {ch}')
        if i > 100:
            break

with open('D:\project\chain_mint_w3_fixed.py', 'w', encoding='utf-8') as f:
    f.write(text)
print('写入完成')
