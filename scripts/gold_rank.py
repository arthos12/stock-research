#!/usr/bin/env python3
"""贵金属个股评分：美股 + A股，按业绩和增长排名"""
import sys, io, math, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import yfinance as yf
import akshare as ak
import pandas as pd

YEARS_BACK = 4

def safe(v):
    if v is None: return None
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except: return None

def pct(v):
    if v is None: return 'N/A'
    return f"+{v:.1f}%" if v >= 0 else f"{v:.1f}%"

def trend(vals):
    c = [v for v in vals if v is not None]
    if len(c) < 2: return 'N/A'
    ups = sum(1 for i in range(1,len(c)) if c[i] > c[i-1])
    n = len(c)-1
    if ups >= n-1 and ups > 0: return 'up'
    if ups <= 1 and n >= 2: return 'down'
    return 'mixed'

def avg(lst):
    c = [v for v in lst if v is not None]
    return sum(c)/len(c) if c else None

# ══════════════════════════════════
# 美股个股评分
# ══════════════════════════════════

US_STOCKS = {
    'NEM':  '全球最大黄金矿商',
    'AEM':  '高品位低成本矿山',
    'KGC':  '中型矿商，多国布局',
    'AU':   'AngloGold，成本改善',
    'PAAS': '最大白银矿商',
    'WPM':  'Streaming，固定低价采购',
    'FNV':  'Royalty，零采矿风险',
}

def score_us(tk):
    try:
        s = yf.Ticker(tk)
        info = s.info
        inc  = s.financials
        cf   = s.cashflow
        if inc is None or inc.empty: return None

        cutoff = pd.Timestamp.now().year - YEARS_BACK
        revs, nis, gms, cxs = [], [], [], []

        for col in sorted(inc.columns, key=lambda c: c.year):
            if col.year < cutoff: continue
            r  = safe(inc.loc['Total Revenue', col] if 'Total Revenue' in inc.index else None)
            g  = safe(inc.loc['Gross Profit',  col] if 'Gross Profit'  in inc.index else None)
            n  = safe(inc.loc['Net Income',    col] if 'Net Income'    in inc.index else None)
            revs.append(r/1e9 if r else None)
            gms.append(g/r*100 if g and r else None)
            nis.append(n/1e9 if n else None)

        if cf is not None and not cf.empty:
            for col in sorted(cf.columns, key=lambda c: c.year):
                if col.year < cutoff: continue
                for f in ['Capital Expenditure','Purchase Of Plant And Equipment']:
                    if f in cf.index:
                        v = safe(cf.loc[f, col])
                        cxs.append(abs(v)/1e9 if v else None)
                        break

        def yoy(s):
            r=[]
            for i in range(1, len(s)):
                if s[i] and s[i-1] and s[i-1]!=0:
                    r.append((s[i]-s[i-1])/abs(s[i-1])*100)
                else: r.append(None)
            return r

        rev_yoys = yoy(revs)
        ni_yoys  = yoy(nis)
        rev_avg  = avg(rev_yoys)
        ni_avg   = avg(ni_yoys)
        gm_trend = trend(gms)
        clean_gm = [v for v in gms if v is not None]
        gm_change = (clean_gm[-1]-clean_gm[0]) if len(clean_gm)>=2 else None
        cx_trend  = trend(cxs)

        score = 0
        rev_sc = 1 if (rev_avg and rev_avg >= 10) else 0;  score += rev_sc
        ni_sc  = 1 if (ni_avg  and ni_avg  > 0 and trend(ni_yoys)=='up') else 0; score += ni_sc
        gm_sc  = 1 if (gm_trend in ('up','mixed') and gm_change and gm_change >= 0) else 0; score += gm_sc
        cx_sc  = 1 if cx_trend == 'up' else 0;  score += cx_sc
        ql_sc  = 1 if (ni_avg and rev_avg and ni_avg > rev_avg) else 0; score += ql_sc

        pe  = safe(info.get('trailingPE') or info.get('forwardPE'))
        gm_latest = clean_gm[-1] if clean_gm else None
        ni_latest = nis[-1] if nis else None
        rev_latest= revs[-1] if revs else None

        return {
            'tk': tk, 'score': score, 'rev_avg': rev_avg, 'ni_avg': ni_avg,
            'latest_gm': gm_latest, 'gm_change': gm_change,
            'latest_rev': rev_latest, 'latest_ni': ni_latest,
            'pe': pe, 'cx_trend': cx_trend,
            'scores': {'营收增速':rev_sc,'利润增速':ni_sc,'毛利率':gm_sc,'资本开支':cx_sc,'利润质量':ql_sc},
        }
    except Exception as e:
        return None

# ══════════════════════════════════
# A股个股评分
# ══════════════════════════════════

A_STOCKS = {
    '601899': '紫金矿业',
    '600547': '山东黄金',
    '600988': '赤峰黄金',
    '600489': '中金黄金',
    '000975': '山金国际',
    '601069': '西部黄金',
    '002155': '湖南黄金',
}

def parse_val(val):
    if val is None or str(val).strip() in ('','False','--','nan'): return None
    s = str(val).strip()
    if s.endswith('%'):
        try: return float(s[:-1])
        except: return None
    mul = 1.0
    if '亿' in s: s = s.replace('亿','')
    elif '万' in s: mul = 0.0001; s = s.replace('万','')
    try: return float(s)*mul
    except: return None

def score_a(code, name):
    try:
        df = ak.stock_financial_abstract_ths(symbol=code, indicator='按年度')
        time.sleep(0.6)
        cutoff = pd.Timestamp.now().year - YEARS_BACK
        revs, rev_yoys, np_yoys, gms = [], [], [], []

        for _, row in df.iterrows():
            y = row.get('报告期')
            if not y or int(y) < cutoff: continue
            revs.append(parse_val(row.get('营业总收入')))
            rev_yoys.append(parse_val(row.get('营业总收入同比增长率')))
            np_yoys.append(parse_val(row.get('净利润同比增长率')))
            gms.append(parse_val(row.get('销售毛利率')))

        if not revs: return None

        rev_avg = avg(rev_yoys)
        ni_avg  = avg(np_yoys)
        clean_gm = [v for v in gms if v is not None]
        gm_change = (clean_gm[-1]-clean_gm[0]) if len(clean_gm)>=2 else None
        gm_trend  = trend(gms)

        score = 0
        rev_sc = 1 if (rev_avg and rev_avg >= 10) else 0;  score += rev_sc
        ni_sc  = 1 if (ni_avg  and ni_avg  > 0 and trend(np_yoys)=='up') else 0; score += ni_sc
        gm_sc  = 1 if (gm_trend in ('up','mixed') and gm_change and gm_change >= 0) else 0; score += gm_sc

        # 从资产负债表取合同负债趋势
        try:
            prefix = f"sh{code}" if code.startswith('6') else f"sz{code}"
            bal = ak.stock_financial_report_sina(stock=prefix, symbol='资产负债表')
            time.sleep(0.6)
            dc = '报告日' if '报告日' in bal.columns else bal.columns[0]
            cl_vals = []
            for _, row in bal[bal[dc].astype(str).str.endswith('1231')].iterrows():
                ys = str(row.get(dc,''))[:4]
                if not ys.isdigit() or int(ys) < cutoff: continue
                total = None
                for f in ['合同负债','合同负债(元)','预收款项','预收账款']:
                    raw = row.get(f)
                    if raw is not None and str(raw).strip() not in ('','nan','--'):
                        try: total = (total or 0) + float(str(raw).replace(',',''))/1e8
                        except: pass
                if total is not None: cl_vals.append(total)
            cl_sc = 1 if trend(cl_vals) == 'up' else 0
        except:
            cl_sc = 0
        score += cl_sc

        # 资本开支
        try:
            prefix = f"sh{code}" if code.startswith('6') else f"sz{code}"
            cf = ak.stock_financial_report_sina(stock=prefix, symbol='现金流量表')
            time.sleep(0.6)
            dc = '报告日' if '报告日' in cf.columns else cf.columns[0]
            cx_vals = []
            for _, row in cf[cf[dc].astype(str).str.endswith('1231')].iterrows():
                ys = str(row.get(dc,''))[:4]
                if not ys.isdigit() or int(ys) < cutoff: continue
                for col in row.index:
                    if '购建固定资产' in str(col):
                        raw = row.get(col)
                        if raw is not None and str(raw).strip() not in ('','nan','--'):
                            try: cx_vals.append(float(str(raw).replace(',',''))/1e8)
                            except: pass
                        break
            cx_sc = 1 if trend(cx_vals) == 'up' else 0
        except:
            cx_sc = 0
        score += cx_sc

        return {
            'code': code, 'name': name, 'score': score,
            'rev_avg': rev_avg, 'ni_avg': ni_avg,
            'latest_gm': clean_gm[-1] if clean_gm else None,
            'gm_change': gm_change,
            'latest_rev': revs[-1] if revs else None,
            'scores': {'营收增速':rev_sc,'利润增速':ni_sc,'毛利率':gm_sc,'合同负债':cl_sc,'资本开支':cx_sc},
        }
    except Exception as e:
        return None

# ══════════════════════════════════
# 主程序
# ══════════════════════════════════

STARS = {5:'★★★★★',4:'★★★★',3:'★★★',2:'★★',1:'★',0:'—'}

print('\n扫描美股贵金属个股...')
us_results = []
for tk, desc in US_STOCKS.items():
    print(f'  {tk}...', end=' ', flush=True)
    r = score_us(tk)
    if r:
        r['desc'] = desc
        us_results.append(r)
        print(f"评分 {r['score']}/5")
    else:
        print('失败')

print('\n扫描A股贵金属个股...')
a_results = []
for code, name in A_STOCKS.items():
    print(f'  {name}({code})...', end=' ', flush=True)
    r = score_a(code, name)
    if r:
        a_results.append(r)
        print(f"评分 {r['score']}/5")
    else:
        print('失败')

# ── 美股报告 ──
us_ranked = sorted(us_results, key=lambda x:(x['score'], x['rev_avg'] or 0), reverse=True)
print()
print('='*88)
print('  美股贵金属个股排名')
print('='*88)
print(f"  {'排名':<3} {'代码':<5} {'评分':<9} {'营收均增':>9} {'利润均增':>9} {'最新毛利率':>10} {'毛利率变化':>10} {'说明'}")
print('  '+'-'*84)
for i, r in enumerate(us_ranked, 1):
    gm  = f"{r['latest_gm']:.1f}%" if r['latest_gm'] else 'N/A'
    gmc = f"{r['gm_change']:+.1f}pct" if r['gm_change'] else 'N/A'
    print(f"  {i:<3} {r['tk']:<5} {r['score']}/5 {STARS.get(r['score'],''):<5} "
          f"{pct(r['rev_avg']):>9} {pct(r['ni_avg']):>9} {gm:>10} {gmc:>10}  {r['desc']}")

print()
print(f"  {'代码':<5} {'营收':^6} {'利润':^6} {'毛利率':^6} {'资本开支':^8} {'利润质量':^8}")
for r in us_ranked:
    sc = r['scores']
    print(f"  {r['tk']:<5} "
          f"{'[+]' if sc['营收增速'] else '[ ]':^6} "
          f"{'[+]' if sc['利润增速'] else '[ ]':^6} "
          f"{'[+]' if sc['毛利率']   else '[ ]':^6} "
          f"{'[+]' if sc['资本开支'] else '[ ]':^8} "
          f"{'[+]' if sc['利润质量'] else '[ ]':^8}")

# ── A股报告 ──
a_ranked = sorted(a_results, key=lambda x:(x['score'], x['rev_avg'] or 0), reverse=True)
print()
print('='*88)
print('  A股贵金属个股排名')
print('='*88)
print(f"  {'排名':<3} {'代码':<8} {'名称':<8} {'评分':<9} {'营收均增':>9} {'利润均增':>9} {'最新毛利率':>10} {'毛利率变化':>10}")
print('  '+'-'*84)
for i, r in enumerate(a_ranked, 1):
    gm  = f"{r['latest_gm']:.1f}%" if r['latest_gm'] else 'N/A'
    gmc = f"{r['gm_change']:+.1f}pct" if r['gm_change'] else 'N/A'
    print(f"  {i:<3} {r['code']:<8} {r['name']:<8} {r['score']}/5 {STARS.get(r['score'],''):<5} "
          f"{pct(r['rev_avg']):>9} {pct(r['ni_avg']):>9} {gm:>10} {gmc:>10}")

print()
print(f"  {'名称':<8} {'营收':^6} {'利润':^6} {'毛利率':^6} {'合同负债':^8} {'资本开支':^8}")
for r in a_ranked:
    sc = r['scores']
    print(f"  {r['name']:<8} "
          f"{'[+]' if sc['营收增速'] else '[ ]':^6} "
          f"{'[+]' if sc['利润增速'] else '[ ]':^6} "
          f"{'[+]' if sc['毛利率']   else '[ ]':^6} "
          f"{'[+]' if sc['合同负债'] else '[ ]':^8} "
          f"{'[+]' if sc['资本开支'] else '[ ]':^8}")

print()
print('='*88)
print('  综合推荐')
print('='*88)
top_us = [r for r in us_ranked if r['score']>=3]
top_a  = [r for r in a_ranked  if r['score']>=3]
print('  美股首选：')
for r in top_us:
    print(f"    {r['tk']}  {r['score']}/5  营收均增{pct(r['rev_avg'])}  利润均增{pct(r['ni_avg'])}  毛利率{r['latest_gm']:.1f}%  {r['desc']}")
print('  A股首选：')
for r in top_a:
    print(f"    {r['name']}({r['code']})  {r['score']}/5  营收均增{pct(r['rev_avg'])}  利润均增{pct(r['ni_avg'])}")
print('='*88)
