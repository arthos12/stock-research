import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.argv = ['industry_research.py', '玻璃玻纤']
exec(open('industry_research.py', encoding='utf-8').read())
