#!/usr/bin/env python3
"""
产业宏观扫描器（第一层）
批量扫描多个行业，按景气度评分排序，输出对比报告
用法：python industry_scanner.py
"""
import sys, os, io, time, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
os.environ['NO_PROXY'] = '*'

import akshare as ak
import pandas as pd

# ── 批量扫描参数（比单行业分析更快）──
TOP_N      = 10   # 每个行业取前10家，加快速度
YEARS_BACK = 4    # 近4年
DELAY      = 0.6

# ── 待扫描行业列表 ──
INDUSTRIES = [
    '自动化设备',
    '机械设备',
    '通用设备',
    '稀土',
    '小金属',
    '国防军工',
    '计算机设备',
    '电力设备',
    '半导体',
    '电池',
    '玻璃玻纤',       # 对照组（已知景气偏弱）
    # ── 芯片产业链 ──
    '模拟芯片设计',
    '数字芯片设计',
    '集成电路制造',
    '集成电路封测',
    # ── CPO / 光模块（算力光互联）──
    '光学光电子',
    '通信网络设备及器件',
    # ── 机器人 ──
    '机器人',
]

# ═══════════════════════════════════════
# 复用 industry_research.py 的数据层
# ═══════════════════════════════════════

def parse_value(val):
    if val is None or val is False or str(val).strip() in ('', 'False', '--', 'nan'):
        return None
    s = str(val).strip()
    if s.endswith('%'):
        try: return float(s[:-1])
        except: return None
    mul = 1.0
    if '亿' in s:   s = s.replace('亿', '')
    elif '万' in s: mul = 0.0001; s = s.replace('万', '')
    try: return float(s) * mul
    except: return None

# 概念板块（与行业板块用不同 API）
CONCEPT_BOARDS = {'存储芯片', '高带宽内存', 'CPO概念', 'AI算力', '卫星互联网', '机器人概念'}

def get_stocks(industry):
    if industry in CONCEPT_BOARDS:
        df = ak.stock_board_concept_cons_em(symbol=industry)
    else:
        df = ak.stock_board_industry_cons_em(symbol=industry)
    df['市净率'] = pd.to_numeric(df['市净率'], errors='coerce')
    return df.dropna(subset=['市净率']).sort_values('市净率').head(TOP_N)[['代码','名称']].reset_index(drop=True)

def fetch_fin(code):
    try:
        df = ak.stock_financial_abstract_ths(symbol=code, indicator='按年度')
        cutoff = pd.Timestamp.now().year - YEARS_BACK
        result = {}
        for _, row in df.iterrows():
            year = row.get('报告期')
            if not year or int(year) < cutoff: continue
            result[int(year)] = {
                'revenue':      parse_value(row.get('营业总收入')),
                'revenue_yoy':  parse_value(row.get('营业总收入同比增长率')),
                'profit_yoy':   parse_value(row.get('净利润同比增长率')),
                'gross_margin': parse_value(row.get('销售毛利率')),
            }
        return result
    except: return {}

def fetch_cl(code):
    try:
        prefix = f"sh{code}" if code.startswith('6') else f"sz{code}"
        bal = ak.stock_financial_report_sina(stock=prefix, symbol='资产负债表')
        dc = '报告日' if '报告日' in bal.columns else bal.columns[0]
        cutoff = pd.Timestamp.now().year - YEARS_BACK
        result = {}
        for _, row in bal[bal[dc].astype(str).str.endswith('1231')].iterrows():
            ys = str(row.get(dc,''))[:4]
            if not ys.isdigit() or int(ys) < cutoff: continue
            total = None
            for f in ['合同负债','合同负债(元)','预收款项','预收账款']:
                raw = row.get(f)
                if raw is not None and str(raw).strip() not in ('','nan','--'):
                    try: total = (total or 0) + float(str(raw).replace(',','')) / 1e8
                    except: pass
            if total is not None: result[int(ys)] = total
        return result
    except: return {}

def fetch_cx(code):
    try:
        prefix = f"sh{code}" if code.startswith('6') else f"sz{code}"
        cf = ak.stock_financial_report_sina(stock=prefix, symbol='现金流量表')
        dc = '报告日' if '报告日' in cf.columns else cf.columns[0]
        cutoff = pd.Timestamp.now().year - YEARS_BACK
        result = {}
        for _, row in cf[cf[dc].astype(str).str.endswith('1231')].iterrows():
            ys = str(row.get(dc,''))[:4]
            if not ys.isdigit() or int(ys) < cutoff: continue
            for col in row.index:
                if '购建固定资产' in str(col):
                    raw = row.get(col)
                    if raw is not None and str(raw).strip() not in ('','nan','--'):
                        try: result[int(ys)] = float(str(raw).replace(',','')) / 1e8
                        except: pass
                    break
        return result
    except: return {}

# ═══════════════════════════════════════
# 聚合 + 评分
# ═══════════════════════════════════════

def trend(vals):
    clean = [v for v in vals if v is not None]
    if len(clean) < 2: return 'N/A'
    ups   = sum(1 for i in range(1,len(clean)) if clean[i] > clean[i-1])
    downs = sum(1 for i in range(1,len(clean)) if clean[i] < clean[i-1])
    n = len(clean) - 1
    if ups   >= n-1 and ups   > 0: return 'up'
    if downs >= n-1 and downs > 0: return 'down'
    return 'mixed'

def scan_industry(industry):
    """扫描单个行业，返回景气度摘要"""
    try:
        stocks = get_stocks(industry)
    except Exception as e:
        return None

    fin_by_year, cl_by_year, cx_by_year = {}, {}, {}

    for _, row in stocks.iterrows():
        code = row['代码']
        fin = fetch_fin(code);  time.sleep(DELAY)
        cl  = fetch_cl(code);   time.sleep(DELAY)
        cx  = fetch_cx(code);   time.sleep(DELAY)

        for year, m in fin.items():
            fin_by_year.setdefault(year, []).append(m)
        for year, v in cl.items():
            cl_by_year.setdefault(year, []).append(v)
        for year, v in cx.items():
            cx_by_year.setdefault(year, []).append(v)

    years = sorted(set(fin_by_year) | set(cl_by_year) | set(cx_by_year))
    if not years: return None

    def avg(lst): return sum(lst)/len(lst) if lst else None

    # 各年聚合
    rev_yoys, profit_yoys, margins, cls, cxs, revenues = [], [], [], [], [], []
    for y in years:
        fins = fin_by_year.get(y, [])
        rev_yoys.append(avg([f['revenue_yoy']  for f in fins if f.get('revenue_yoy')  is not None]))
        profit_yoys.append(avg([f['profit_yoy'] for f in fins if f.get('profit_yoy')  is not None]))
        margins.append(avg([f['gross_margin']   for f in fins if f.get('gross_margin') is not None]))
        cls.append(sum(cl_by_year.get(y, [])) if cl_by_year.get(y) else None)
        cxs.append(sum(cx_by_year.get(y, [])) if cx_by_year.get(y) else None)
        revenues.append(sum(f['revenue'] for f in fins if f.get('revenue') is not None) or None)

    # 评分（对照策略文档五大指标）
    score = 0

    # 1. 营收增速
    clean_rev = [v for v in rev_yoys if v is not None]
    rev_avg = sum(clean_rev)/len(clean_rev) if clean_rev else None
    rev_score = 1 if (rev_avg and rev_avg >= 15 and trend(rev_yoys) in ('up','mixed')) else 0
    score += rev_score

    # 2. 净利润增速
    clean_np = [v for v in profit_yoys if v is not None]
    np_avg = sum(clean_np)/len(clean_np) if clean_np else None
    np_score = 1 if (np_avg and np_avg > 0 and trend(profit_yoys) == 'up') else 0
    score += np_score

    # 3. 毛利率趋势
    gm_trend = trend(margins)
    clean_gm = [v for v in margins if v is not None]
    gm_change = (clean_gm[-1] - clean_gm[0]) if len(clean_gm) >= 2 else None
    gm_score = 1 if (gm_trend == 'up' and gm_change and gm_change >= 1) else 0
    score += gm_score

    # 4. 合同负债
    cl_trend = trend(cls)
    cl_score = 1 if cl_trend == 'up' else 0
    score += cl_score

    # 5. 资本开支
    cx_trend = trend(cxs)
    cx_score = 1 if cx_trend == 'up' else 0
    score += cx_score

    # 红旗检测
    red_flags = []
    if gm_change and gm_change <= -8:
        red_flags.append('毛利率累计下降超8pct')
    if np_avg and np_avg < -30:
        red_flags.append('利润持续大幅恶化')
    if cl_trend == 'down' and cx_trend == 'down':
        red_flags.append('订单+资本开支双收缩')

    latest_year = years[-1]
    latest_rev  = revenues[-1] if revenues else None
    latest_gm   = clean_gm[-1] if clean_gm else None

    return {
        'industry':    industry,
        'score':       score,
        'companies':   len(stocks),
        'rev_avg_yoy': rev_avg,
        'np_avg_yoy':  np_avg,
        'latest_gm':   latest_gm,
        'gm_change':   gm_change,
        'cl_trend':    cl_trend,
        'cx_trend':    cx_trend,
        'latest_rev':  latest_rev,
        'red_flags':   red_flags,
        'years':       years,
        'scores':      {
            '营收增速': rev_score, '利润增速': np_score,
            '毛利率':   gm_score,  '合同负债': cl_score, '资本开支': cx_score
        }
    }

# ═══════════════════════════════════════
# 报告输出
# ═══════════════════════════════════════

STARS = {5:'★★★★★', 4:'★★★★', 3:'★★★', 2:'★★', 1:'★', 0:'—'}
VERDICTS = {
    (4,5): '强景气  增长型黑洞',
    (3,3): '温和景气  稳定增长',
    (2,2): '景气一般  信号混杂',
    (0,1): '景气偏弱  死亡型黑洞',
}
def verdict(s):
    if s >= 4: return '强景气  增长型黑洞'
    if s == 3: return '温和景气  稳定增长'
    if s == 2: return '景气一般  信号混杂'
    return '景气偏弱  死亡型黑洞'

def fmt_pct(v):
    if v is None: return '  N/A '
    arrow = '▲' if v > 0 else '▼'
    return f"{arrow}{abs(v):.1f}%"

def fmt_amt(v):
    if v is None: return 'N/A'
    return f"{v:.0f}亿" if abs(v) >= 100 else f"{v:.1f}亿"

def print_summary(results):
    valid = [r for r in results if r]
    ranked = sorted(valid, key=lambda x: (x['score'], x['rev_avg_yoy'] or 0), reverse=True)

    print()
    print('=' * 78)
    print('  产业宏观扫描报告（第一层）')
    print(f'  扫描行业：{len(valid)}个  |  策略：5大指标，满分5分')
    print('=' * 78)
    print()
    print(f"  {'排名':<4} {'行业':<10} {'评分':<8} {'营收均增':<9} {'利润均增':<9} {'最新毛利率':<10} {'毛利率变化':<10} {'景气判断'}")
    print('  ' + '─' * 74)

    for i, r in enumerate(ranked, 1):
        stars = STARS.get(r['score'], '—')
        gm    = f"{r['latest_gm']:.1f}%" if r['latest_gm'] else 'N/A'
        gmc   = (f"{r['gm_change']:+.1f}pct" if r['gm_change'] else 'N/A')
        flag  = ' [!]' if r['red_flags'] else ''
        print(f"  {i:<4} {r['industry']:<10} {r['score']}/5 {stars:<6} "
              f"{fmt_pct(r['rev_avg_yoy']):<9} {fmt_pct(r['np_avg_yoy']):<9} "
              f"{gm:<10} {gmc:<10} {verdict(r['score'])}{flag}")

    print()
    print('─' * 78)
    print('  各行业五大指标明细')
    print('─' * 78)
    print(f"  {'行业':<10} {'营收':^6} {'利润':^6} {'毛利率':^6} {'合同负债':^8} {'资本开支':^8}  红旗")
    for r in ranked:
        sc = r['scores']
        flags = ' / '.join(r['red_flags']) if r['red_flags'] else ''
        print(f"  {r['industry']:<10} "
              f"{'[+]' if sc['营收增速'] else '[ ]':^6} "
              f"{'[+]' if sc['利润增速'] else '[ ]':^6} "
              f"{'[+]' if sc['毛利率']   else '[ ]':^6} "
              f"{'[+]' if sc['合同负债'] else '[ ]':^8} "
              f"{'[+]' if sc['资本开支'] else '[ ]':^8}  {flags}")

    print()
    print('  【增长型黑洞】评分 >= 3 的行业：')
    growth = [r for r in ranked if r['score'] >= 3]
    if growth:
        for r in growth:
            rev  = fmt_amt(r['latest_rev'])
            print(f"    {r['industry']}  {r['score']}/5分  "
                  f"营收均增{fmt_pct(r['rev_avg_yoy'])}  "
                  f"毛利率{r['latest_gm']:.1f}%  "
                  f"行业规模≈{rev}")
    else:
        print('    本次扫描未发现强景气行业')

    print()
    print('  【死亡型黑洞】评分 <= 1 且有红旗的行业：')
    danger = [r for r in ranked if r['score'] <= 1 and r['red_flags']]
    if danger:
        for r in danger:
            print(f"    {r['industry']}  {r['score']}/5分  红旗：{' / '.join(r['red_flags'])}")
    else:
        print('    无')
    print('=' * 78)


# ═══════════════════════════════════════
# 主程序
# ═══════════════════════════════════════

if __name__ == '__main__':
    import datetime
    industries = sys.argv[1:] if len(sys.argv) > 1 else INDUSTRIES
    results = []
    total = len(industries)

    print(f'\n开始宏观产业扫描，共 {total} 个行业...')
    print(f'预计耗时：约 {total * TOP_N * 3 * DELAY / 60:.0f} 分钟\n')

    for i, ind in enumerate(industries, 1):
        print(f'[{i}/{total}] 扫描：{ind}...', end=' ', flush=True)
        r = scan_industry(ind)
        if r:
            print(f"完成  评分 {r['score']}/5")
        else:
            print('失败')
        results.append(r)

    print_summary(results)

    # 保存 JSON 供 Notion 推送脚本读取
    valid = [r for r in results if r]
    ranked = sorted(valid, key=lambda x: (x['score'], x['rev_avg_yoy'] or 0), reverse=True)
    out = {
        'scan_date': datetime.date.today().isoformat(),
        'total_industries': len(valid),
        'results': ranked
    }
    json_path = os.path.join(os.path.dirname(__file__) or '.', 'industry_scan_latest.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f'\n[JSON] 已保存至 {json_path}')
