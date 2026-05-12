#!/usr/bin/env python3
"""
美股产业扫描器
用相同的五指标框架扫描美股核心产业，按景气度评分排序
用法：python us_sector_scanner.py
     python us_sector_scanner.py 存储 芯片      # 只跑指定分组
"""
import sys, io, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
os_environ_set = False
try:
    import os; os.environ['NO_PROXY'] = ''  # 美股接口需要走代理
except: pass

import yfinance as yf
import pandas as pd

YEARS_BACK = 4
DELAY      = 0.5

# ══════════════════════════════════════════════════════════
# 美股产业代表公司（每组8-12只，覆盖产业链各环节）
# ══════════════════════════════════════════════════════════
SECTORS = {
    "存储": {
        "desc": "DRAM / NAND / HBM",
        "tickers": ["MU", "WDC", "STX", "VIST"],
    },
    "AI算力芯片": {
        "desc": "GPU / AI加速器 / 推理芯片",
        "tickers": ["NVDA", "AMD", "INTC", "QCOM"],
    },
    "半导体设备": {
        "desc": "光刻 / 刻蚀 / 沉积设备",
        "tickers": ["AMAT", "LRCX", "KLAC", "ONTO"],
    },
    "CPO光模块": {
        "desc": "光互联 / 共封装光学 / 光模块",
        "tickers": ["COHR", "LITE", "IIVI", "NPAB"],
    },
    "芯片设计": {
        "desc": "模拟/混合信号/网络芯片",
        "tickers": ["AVGO", "MRVL", "TXN", "ADI", "NXPI"],
    },
    "云计算算力": {
        "desc": "超大规模数据中心运营商",
        "tickers": ["MSFT", "AMZN", "GOOGL", "META"],
    },
    "贵金属": {
        "desc": "黄金 / 白银矿企",
        "tickers": ["NEM", "GOLD", "WPM", "AEM", "PAAS"],
    },
    "机器人": {
        "desc": "工业机器人 / 人形机器人",
        "tickers": ["FANUC", "ISRG", "ABB", "TER"],
    },
}

# ══════════════════════════════════════════════════════════
# 数据拉取
# ══════════════════════════════════════════════════════════

def _safe(val):
    """将 pandas NaN / None 统一转成 Python None"""
    if val is None: return None
    try:
        import math
        if math.isnan(float(val)): return None
        return float(val)
    except:
        return None

def fetch_us_financials(ticker):
    """拉取年度财务数据，返回按年 dict"""
    try:
        stk = yf.Ticker(ticker)
        inc = stk.financials          # 利润表（列=日期，行=科目）
        if inc is None or inc.empty:
            return {}

        cutoff = pd.Timestamp.now().year - YEARS_BACK
        result = {}

        for col in inc.columns:
            year = col.year
            if year < cutoff:
                continue
            try:
                rev   = _safe(inc.loc['Total Revenue', col] if 'Total Revenue' in inc.index else None)
                gross = _safe(inc.loc['Gross Profit',  col] if 'Gross Profit'  in inc.index else None)
                ni    = _safe(inc.loc['Net Income',    col] if 'Net Income'    in inc.index else None)

                gm = (gross / rev * 100) if (rev and gross and rev != 0) else None
                result[year] = {
                    'revenue':      rev   / 1e9 if rev   else None,
                    'gross_margin': gm,
                    'net_income':   ni    / 1e9 if ni    else None,
                }
            except:
                pass
        return result
    except:
        return {}

def fetch_us_capex(ticker):
    """拉取资本开支（现金流量表）"""
    try:
        stk = yf.Ticker(ticker)
        cf  = stk.cashflow
        if cf is None or cf.empty:
            return {}
        cutoff = pd.Timestamp.now().year - YEARS_BACK
        result = {}
        for col in cf.columns:
            year = col.year
            if year < cutoff:
                continue
            for field in ['Capital Expenditure', 'Purchase Of Plant And Equipment', 'Capital Expenditures']:
                if field in cf.index:
                    val = cf.loc[field, col]
                    if val is not None and pd.notna(val):
                        result[year] = abs(float(val)) / 1e9
                    break
        return result
    except:
        return {}

# ══════════════════════════════════════════════════════════
# 聚合 + 评分
# ══════════════════════════════════════════════════════════

def yoy(series):
    """计算同比增速列表"""
    rates = []
    for i in range(1, len(series)):
        prev, curr = series[i-1], series[i]
        if prev and curr and prev != 0:
            rates.append((curr - prev) / abs(prev) * 100)
        else:
            rates.append(None)
    return rates

def trend(vals):
    clean = [v for v in vals if v is not None]
    if len(clean) < 2: return 'N/A'
    ups   = sum(1 for i in range(1, len(clean)) if clean[i] > clean[i-1])
    downs = sum(1 for i in range(1, len(clean)) if clean[i] < clean[i-1])
    n = len(clean) - 1
    if ups   >= n-1 and ups   > 0: return 'up'
    if downs >= n-1 and downs > 0: return 'down'
    return 'mixed'

def avg(lst):
    import math
    clean = [v for v in lst if v is not None and not (isinstance(v, float) and math.isnan(v))]
    return sum(clean) / len(clean) if clean else None

def scan_sector(name, info):
    tickers = info['tickers']
    fin_by_year = {}
    cx_by_year  = {}

    for tk in tickers:
        fin = fetch_us_financials(tk)
        time.sleep(DELAY)
        cx  = fetch_us_capex(tk)
        time.sleep(DELAY)

        for year, m in fin.items():
            fin_by_year.setdefault(year, []).append(m)
        for year, v in cx.items():
            cx_by_year.setdefault(year, []).append(v)

    years = sorted(set(fin_by_year) | set(cx_by_year))
    if not years:
        return None

    revenues  = [avg([f['revenue']      for f in fin_by_year.get(y, []) if f.get('revenue')      is not None]) for y in years]
    margins   = [avg([f['gross_margin'] for f in fin_by_year.get(y, []) if f.get('gross_margin') is not None]) for y in years]
    net_incs  = [avg([f['net_income']   for f in fin_by_year.get(y, []) if f.get('net_income')   is not None]) for y in years]
    cxs       = [sum(cx_by_year.get(y, [])) if cx_by_year.get(y) else None for y in years]

    rev_yoys = yoy(revenues)
    ni_yoys  = yoy(net_incs)

    rev_avg  = avg(rev_yoys)
    ni_avg   = avg(ni_yoys)
    gm_trend = trend(margins)
    clean_gm = [v for v in margins if v is not None]
    gm_change = (clean_gm[-1] - clean_gm[0]) if len(clean_gm) >= 2 else None
    cx_trend  = trend(cxs)

    score = 0

    # 1. 营收增速
    rev_score = 1 if (rev_avg and rev_avg >= 15 and trend(rev_yoys) in ('up','mixed')) else 0
    score += rev_score

    # 2. 净利润增速
    ni_score = 1 if (ni_avg and ni_avg > 0 and trend(ni_yoys) == 'up') else 0
    score += ni_score

    # 3. 毛利率趋势
    gm_score = 1 if (gm_trend == 'up' and gm_change and gm_change >= 1) else 0
    score += gm_score

    # 4. 资本开支趋势（替代合同负债，美股用 capex 扩张信心）
    cx_score = 1 if cx_trend == 'up' else 0
    score += cx_score

    # 5. 利润率 > 营收增速（规模效应）
    quality_score = 1 if (ni_avg and rev_avg and ni_avg > rev_avg) else 0
    score += quality_score

    red_flags = []
    if gm_change and gm_change <= -8:
        red_flags.append('毛利率累计下降超8pct')
    if ni_avg and ni_avg < -30:
        red_flags.append('利润持续大幅恶化')
    if cx_trend == 'down' and ni_avg and ni_avg < 0:
        red_flags.append('资本开支收缩+持续亏损')

    return {
        'sector':    name,
        'desc':      info['desc'],
        'score':     score,
        'tickers':   tickers,
        'rev_avg':   rev_avg,
        'ni_avg':    ni_avg,
        'latest_gm': clean_gm[-1] if clean_gm else None,
        'gm_change': gm_change,
        'cx_trend':  cx_trend,
        'red_flags': red_flags,
        'years':     years,
        'scores':    {'营收增速': rev_score, '利润增速': ni_score,
                      '毛利率':   gm_score,  '资本开支': cx_score, '利润质量': quality_score},
    }

# ══════════════════════════════════════════════════════════
# 报告输出
# ══════════════════════════════════════════════════════════

STARS = {5:'★★★★★', 4:'★★★★', 3:'★★★', 2:'★★', 1:'★', 0:'—'}

def verdict(s):
    if s >= 4: return '强景气  增长型黑洞'
    if s == 3: return '温和景气  稳定增长'
    if s == 2: return '景气一般  信号混杂'
    return '景气偏弱  死亡型黑洞'

def fmt_pct(v):
    if v is None: return '  N/A '
    return f"{'▲' if v>0 else '▼'}{abs(v):.1f}%"

def print_report(results):
    valid  = [r for r in results if r]
    ranked = sorted(valid, key=lambda x: (x['score'], x['rev_avg'] or 0), reverse=True)

    print()
    print('=' * 82)
    print('  美股产业宏观扫描报告')
    print(f'  扫描行业：{len(valid)} 个  |  5大指标满分5分  |  数据：yfinance')
    print('=' * 82)
    print(f"\n  {'排名':<4} {'产业':<12} {'细分':<20} {'评分':<8} {'营收均增':<9} {'利润均增':<9} {'最新毛利率':<10} {'毛利率变化':<10} {'景气判断'}")
    print('  ' + '─' * 78)

    for i, r in enumerate(ranked, 1):
        stars = STARS.get(r['score'], '—')
        gm    = f"{r['latest_gm']:.1f}%" if r['latest_gm'] else 'N/A'
        gmc   = f"{r['gm_change']:+.1f}pct" if r['gm_change'] else 'N/A'
        flag  = ' [!]' if r['red_flags'] else ''
        print(f"  {i:<4} {r['sector']:<12} {r['desc']:<20} {r['score']}/5 {stars:<6} "
              f"{fmt_pct(r['rev_avg']):<9} {fmt_pct(r['ni_avg']):<9} "
              f"{gm:<10} {gmc:<10} {verdict(r['score'])}{flag}")

    print()
    print('─' * 82)
    print('  五大指标明细')
    print('─' * 82)
    print(f"  {'产业':<12} {'营收':^6} {'利润':^6} {'毛利率':^6} {'资本开支':^8} {'利润质量':^8}  代表公司")
    for r in ranked:
        sc = r['scores']
        flags = ' / '.join(r['red_flags']) if r['red_flags'] else ''
        tks   = ' '.join(r['tickers'][:4])
        print(f"  {r['sector']:<12} "
              f"{'[+]' if sc['营收增速'] else '[ ]':^6} "
              f"{'[+]' if sc['利润增速'] else '[ ]':^6} "
              f"{'[+]' if sc['毛利率']   else '[ ]':^6} "
              f"{'[+]' if sc['资本开支'] else '[ ]':^8} "
              f"{'[+]' if sc['利润质量'] else '[ ]':^8}  {tks}  {flags}")

    print()
    growth = [r for r in ranked if r['score'] >= 3]
    print('  【增长型黑洞】评分 >= 3：')
    if growth:
        for r in growth:
            print(f"    {r['sector']}（{r['desc']}）  {r['score']}/5  "
                  f"营收均增{fmt_pct(r['rev_avg'])}  毛利率{r['latest_gm']:.1f}%  "
                  f"代表：{' '.join(r['tickers'][:3])}")
    else:
        print('    无')

    danger = [r for r in ranked if r['score'] <= 1 and r['red_flags']]
    print()
    print('  【死亡型黑洞】评分 <= 1 且有红旗：')
    if danger:
        for r in danger:
            print(f"    {r['sector']}  {r['score']}/5  红旗：{' / '.join(r['red_flags'])}")
    else:
        print('    无')
    print('=' * 82)


# ══════════════════════════════════════════════════════════
# 主程序
# ══════════════════════════════════════════════════════════

if __name__ == '__main__':
    args = sys.argv[1:]
    sectors_to_run = {k: v for k, v in SECTORS.items() if not args or k in args}
    total = len(sectors_to_run)

    print(f'\n开始美股产业扫描，共 {total} 个产业...')
    print(f'预计耗时：约 {total * len(list(SECTORS.values())[0]["tickers"]) * 2 * DELAY / 60:.0f} 分钟\n')

    results = []
    for i, (name, info) in enumerate(sectors_to_run.items(), 1):
        print(f'[{i}/{total}] 扫描：{name}（{info["desc"]}）...', end=' ', flush=True)
        r = scan_sector(name, info)
        if r:
            print(f"完成  评分 {r['score']}/5")
        else:
            print('失败')
        results.append(r)

    print_report(results)
