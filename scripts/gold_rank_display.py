#!/usr/bin/env python3
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

with open('D:/project/data/gold_us_json.txt', encoding='utf-8-sig') as f:
    us = json.load(f)
with open('D:/project/data/gold_a_json.txt', encoding='utf-8-sig') as f:
    a = json.load(f)

STARS = {5:'★★★★★', 4:'★★★★', 3:'★★★', 2:'★★', 1:'★', 0:'—'}

def fp(v):
    if v is None: return 'N/A'
    return ('+' if v >= 0 else '') + f'{v:.1f}%'

us_ranked = sorted(us, key=lambda x: (x['score'], x.get('rev_avg') or 0), reverse=True)
a_ranked  = sorted(a,  key=lambda x: (x['score'], x.get('rev_avg') or 0), reverse=True)

# ── 美股 ──
print()
print('=' * 96)
print('  美股贵金属个股排名  （5指标评分，满分5分）')
print('=' * 96)
H = ['排名','代码','类型','评分','营收均增','利润均增','最新毛利率','毛利率变化','特点']
print(f"  {H[0]:<3} {H[1]:<5} {H[2]:<10} {H[3]:<9} {H[4]:>9} {H[5]:>9} {H[6]:>10} {H[7]:>11}  {H[8]}")
print('  ' + '-' * 90)
for i, r in enumerate(us_ranked, 1):
    gm  = f"{r['latest_gm']:.1f}%" if r.get('latest_gm') else 'N/A'
    gmc = f"{r['gm_change']:+.1f}pct" if r.get('gm_change') else 'N/A'
    star = STARS.get(r['score'], '')
    print(f"  {i:<3} {r['tk']:<5} {r['biz']:<10} {r['score']}/5 {star:<5} "
          f"{fp(r.get('rev_avg')):>9} {fp(r.get('ni_avg')):>9} "
          f"{gm:>10} {gmc:>11}  {r['note']}")

print()
print(f"  {'代码':<5} {'营收':^6} {'利润':^6} {'毛利率':^6} {'资本开支':^8} {'利润质量':^8}")
for r in us_ranked:
    sc = r['scores']
    print(f"  {r['tk']:<5}"
          f" {'[+]' if sc['营收增速'] else '[ ]':^6}"
          f" {'[+]' if sc['利润增速'] else '[ ]':^6}"
          f" {'[+]' if sc['毛利率']   else '[ ]':^6}"
          f" {'[+]' if sc['资本开支'] else '[ ]':^8}"
          f" {'[+]' if sc['利润质量'] else '[ ]':^8}")

# ── A股 ──
print()
print('=' * 96)
print('  A股贵金属个股排名  （5指标评分，满分5分）')
print('=' * 96)
H2 = ['排名','代码','名称','评分','营收均增','利润均增','最新毛利率','毛利率变化','特点']
print(f"  {H2[0]:<3} {H2[1]:<8} {H2[2]:<8} {H2[3]:<9} {H2[4]:>9} {H2[5]:>9} {H2[6]:>10} {H2[7]:>11}  {H2[8]}")
print('  ' + '-' * 90)
for i, r in enumerate(a_ranked, 1):
    gm  = f"{r['latest_gm']:.1f}%" if r.get('latest_gm') else 'N/A'
    gmc = f"{r['gm_change']:+.1f}pct" if r.get('gm_change') else 'N/A'
    star = STARS.get(r['score'], '')
    print(f"  {i:<3} {r['code']:<8} {r['name']:<8} {r['score']}/5 {star:<5} "
          f"{fp(r.get('rev_avg')):>9} {fp(r.get('ni_avg')):>9} "
          f"{gm:>10} {gmc:>11}  {r['note']}")

print()
print(f"  {'名称':<8} {'营收':^6} {'利润':^6} {'毛利率':^6} {'合同负债':^8} {'资本开支':^8}")
for r in a_ranked:
    sc = r['scores']
    print(f"  {r['name']:<8}"
          f" {'[+]' if sc['营收增速'] else '[ ]':^6}"
          f" {'[+]' if sc['利润增速'] else '[ ]':^6}"
          f" {'[+]' if sc['毛利率']   else '[ ]':^6}"
          f" {'[+]' if sc['合同负债'] else '[ ]':^8}"
          f" {'[+]' if sc['资本开支'] else '[ ]':^8}")

# ── 综合推荐 ──
print()
print('=' * 96)
print('  综合推荐  （评分 >= 3）')
print('=' * 96)
print('  美股：')
for r in us_ranked:
    if r['score'] >= 3:
        gm = f"{r['latest_gm']:.1f}%" if r.get('latest_gm') else 'N/A'
        pe_s = f"PE {r['pe']:.1f}x" if r.get('pe') else ''
        print(f"    {r['score']}/5 {STARS[r['score']]}  {r['tk']} ({r['biz']})  "
              f"营收均增{fp(r.get('rev_avg'))}  利润均增{fp(r.get('ni_avg'))}  毛利率{gm}  {pe_s}  {r['note']}")

print('  A股：')
for r in a_ranked:
    if r['score'] >= 3:
        gm = f"{r['latest_gm']:.1f}%" if r.get('latest_gm') else 'N/A'
        pe_s = f"PE {r['pe']:.1f}x" if r.get('pe') else ''
        print(f"    {r['score']}/5 {STARS[r['score']]}  {r['name']} ({r['code']})  "
              f"营收均增{fp(r.get('rev_avg'))}  利润均增{fp(r.get('ni_avg'))}  毛利率{gm}  {pe_s}  {r['note']}")
print('=' * 96)
