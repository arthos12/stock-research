#!/usr/bin/env python3
"""
产业景气度研究脚本 v2.0
策略文档：industry_strategy.md
用法：
  python industry_research.py 玻璃玻纤
  python industry_research.py 机械设备
"""
import sys
import os
import time
import akshare as ak
import pandas as pd

os.environ['NO_PROXY'] = '*'

# ── 策略参数（对应 industry_strategy.md 数据采集规则）──
TOP_N = 15
YEARS_BACK = 5
REQUEST_DELAY = 0.8

# ── 景气度评分阈值（对应 industry_strategy.md 各指标判断标准）──
THRESHOLDS = {
    'revenue_yoy_strong':    15.0,   # 营收增速强信号（%）
    'revenue_yoy_mild':       5.0,   # 营收增速温和
    'gross_margin_rise':      1.0,   # 毛利率年均上升（百分点）
    'gross_margin_drop_warn': 5.0,   # 红旗：累计下降超此值
    'cl_growth_strong':      20.0,   # 合同负债增速强信号（%）
    'capex_ratio_strong':    10.0,   # 强信号：capex/营收比例（%）
    'profit_quality_warn':    0.0,   # 净利润增速低于此值触发警告
}


# ═══════════════════════════════════════
# 数据获取层
# ═══════════════════════════════════════

def get_industry_stocks(industry_name):
    df = ak.stock_board_industry_cons_em(symbol=industry_name)
    df['市净率'] = pd.to_numeric(df['市净率'], errors='coerce')
    df = df.dropna(subset=['市净率']).sort_values('市净率').head(TOP_N)
    return df[['代码', '名称']].reset_index(drop=True)


def parse_value(val):
    """解析财务摘要中的字符串数值，统一转为 float（亿元 or 百分比原值）"""
    if val is None or val is False or str(val).strip() in ('', 'False', '--', 'nan'):
        return None
    s = str(val).strip()
    if s.endswith('%'):
        try:
            return float(s[:-1])
        except Exception:
            return None
    mul = 1.0
    if '亿' in s:
        s = s.replace('亿', '')
    elif '万' in s:
        mul = 0.0001
        s = s.replace('万', '')
    try:
        return float(s) * mul
    except Exception:
        return None


def fetch_financial_summary(code):
    """营收/净利润增速、毛利率、ROE（同花顺财务摘要，按年度）"""
    try:
        df = ak.stock_financial_abstract_ths(symbol=code, indicator='按年度')
        current_year = pd.Timestamp.now().year
        cutoff = current_year - YEARS_BACK
        result = {}
        for _, row in df.iterrows():
            year = row.get('报告期')
            if not year or int(year) < cutoff:
                continue
            result[int(year)] = {
                'revenue':       parse_value(row.get('营业总收入')),
                'revenue_yoy':   parse_value(row.get('营业总收入同比增长率')),
                'profit':        parse_value(row.get('净利润')),
                'profit_yoy':    parse_value(row.get('净利润同比增长率')),
                'gross_margin':  parse_value(row.get('销售毛利率')),
                'roe':           parse_value(row.get('净资产收益率-摊薄')),
            }
        return result
    except Exception:
        return {}


def fetch_balance_sheet(code):
    """合同负债 + 预收款项（资产负债表，新浪，返回亿元）"""
    try:
        prefix = f"sh{code}" if code.startswith('6') else f"sz{code}"
        bal = ak.stock_financial_report_sina(stock=prefix, symbol='资产负债表')
        date_col = '报告日' if '报告日' in bal.columns else bal.columns[0]
        annual = bal[bal[date_col].astype(str).str.endswith('1231')]
        current_year = pd.Timestamp.now().year
        cutoff = current_year - YEARS_BACK
        result = {}
        for _, row in annual.iterrows():
            year_str = str(row.get(date_col, ''))[:4]
            if not year_str.isdigit() or int(year_str) < cutoff:
                continue
            year = int(year_str)
            total = None
            for field in ['合同负债', '合同负债(元)', '预收款项', '预收账款']:
                raw = row.get(field)
                if raw is not None and str(raw).strip() not in ('', 'nan', '--'):
                    try:
                        v = float(str(raw).replace(',', '')) / 1e8
                        total = (total or 0) + v
                    except Exception:
                        pass
            result[year] = total
        return result
    except Exception:
        return {}


def fetch_capex(code):
    """资本开支（现金流量表，新浪，返回亿元）"""
    try:
        prefix = f"sh{code}" if code.startswith('6') else f"sz{code}"
        cf = ak.stock_financial_report_sina(stock=prefix, symbol='现金流量表')
        date_col = '报告日' if '报告日' in cf.columns else cf.columns[0]
        annual = cf[cf[date_col].astype(str).str.endswith('1231')]
        current_year = pd.Timestamp.now().year
        cutoff = current_year - YEARS_BACK
        result = {}
        for _, row in annual.iterrows():
            year_str = str(row.get(date_col, ''))[:4]
            if not year_str.isdigit() or int(year_str) < cutoff:
                continue
            year = int(year_str)
            for col in row.index:
                if '购建固定资产' in str(col):
                    raw = row.get(col)
                    if raw is not None and str(raw).strip() not in ('', 'nan', '--'):
                        try:
                            result[year] = float(str(raw).replace(',', '')) / 1e8
                        except Exception:
                            pass
                    break
        return result
    except Exception:
        return {}


# ═══════════════════════════════════════
# 聚合层
# ═══════════════════════════════════════

def aggregate(stocks_df):
    """批量拉取并聚合为行业级指标"""
    fin_by_year = {}    # year -> [metrics]
    cl_by_year = {}     # year -> [亿]
    cx_by_year = {}     # year -> [亿]
    rev_by_year = {}    # year -> [亿]（用于 capex/revenue 比）

    total = len(stocks_df)
    for i, row in stocks_df.iterrows():
        code, name = row['代码'], row['名称']
        print(f"  [{i+1}/{total}] {name}（{code}）", end=' ', flush=True)

        fin = fetch_financial_summary(code)
        time.sleep(REQUEST_DELAY)
        bal = fetch_balance_sheet(code)
        time.sleep(REQUEST_DELAY)
        cx = fetch_capex(code)
        time.sleep(REQUEST_DELAY)

        for year, m in fin.items():
            fin_by_year.setdefault(year, []).append(m)
            if m.get('revenue') is not None:
                rev_by_year.setdefault(year, []).append(m['revenue'])

        for year, cl in bal.items():
            if cl is not None:
                cl_by_year.setdefault(year, []).append(cl)

        for year, capex in cx.items():
            if capex is not None:
                cx_by_year.setdefault(year, []).append(capex)

        print("[OK]")

    years = sorted(set(fin_by_year) | set(cl_by_year) | set(cx_by_year))
    out = {}
    for year in years:
        agg = {'year': year}
        fins = fin_by_year.get(year, [])
        if fins:
            agg['n'] = len(fins)
            for key in ['revenue_yoy', 'profit_yoy', 'gross_margin', 'roe']:
                vals = [f[key] for f in fins if f.get(key) is not None]
                agg[key] = sum(vals) / len(vals) if vals else None
            agg['total_revenue'] = sum(rev_by_year.get(year, []) or [None]) if rev_by_year.get(year) else None
            agg['total_profit'] = sum(f['profit'] for f in fins if f.get('profit') is not None) or None

        cls = cl_by_year.get(year, [])
        agg['total_cl'] = sum(cls) if cls else None
        agg['cl_n'] = len(cls)

        cxs = cx_by_year.get(year, [])
        agg['total_capex'] = sum(cxs) if cxs else None
        agg['capex_n'] = len(cxs)

        out[year] = agg
    return out


# ═══════════════════════════════════════
# 分析层（对应 industry_strategy.md）
# ═══════════════════════════════════════

def trend(vals):
    """判断一组数值的趋势方向"""
    clean = [v for v in vals if v is not None]
    if len(clean) < 2:
        return 'insufficient'
    ups = sum(1 for i in range(1, len(clean)) if clean[i] > clean[i-1])
    downs = sum(1 for i in range(1, len(clean)) if clean[i] < clean[i-1])
    n = len(clean) - 1
    if ups >= n - 1 and ups > 0:
        return 'up'
    if downs >= n - 1 and downs > 0:
        return 'down'
    return 'mixed'


def score_indicator(label, vals, agg, mode='up_good'):
    """
    对单个指标评分，返回 (score: 0/1, signal: str, flag: str)
    mode: 'up_good' | 'stable_good'
    """
    clean = [v for v in vals if v is not None]
    if len(clean) < 2:
        return 0, '数据不足', ''

    t = trend(vals)
    latest = clean[-1]
    flag = ''

    # 营收增速
    if label == 'revenue_yoy':
        avg = sum(clean) / len(clean)
        if t == 'up' and avg >= THRESHOLDS['revenue_yoy_strong']:
            return 1, f'持续加速增长，均值 {avg:.1f}%', ''
        if avg >= THRESHOLDS['revenue_yoy_mild']:
            return 0, f'温和增长，均值 {avg:.1f}%', ''
        return 0, f'增速偏低或下滑，均值 {avg:.1f}%', '红旗' if avg < 0 else ''

    # 净利润增速
    if label == 'profit_yoy':
        avg = sum(clean) / len(clean)
        if t == 'up' and avg > 0:
            return 1, f'利润持续改善，均值 {avg:.1f}%', ''
        if avg < THRESHOLDS['profit_quality_warn']:
            flag = '红旗：利润持续恶化'
        return 0, f'利润增速均值 {avg:.1f}%', flag

    # 毛利率
    if label == 'gross_margin':
        total_change = clean[-1] - clean[0] if len(clean) >= 2 else 0
        annual_change = total_change / (len(clean) - 1) if len(clean) >= 2 else 0
        if t == 'up' and annual_change >= THRESHOLDS['gross_margin_rise']:
            return 1, f'定价权持续增强，年均 +{annual_change:.1f}pct', ''
        if total_change <= -THRESHOLDS['gross_margin_drop_warn']:
            flag = f'红旗：毛利率累计下降 {abs(total_change):.1f}pct，价格战严重'
        return 0, f'毛利率趋势：{t}，最新 {latest:.1f}%', flag

    # 合同负债
    if label == 'cl':
        if t == 'up':
            growth = (clean[-1] / clean[0] - 1) * 100 if clean[0] else 0
            if growth >= THRESHOLDS['cl_growth_strong']:
                return 1, f'订单积累强，{len(clean)}年累计增长 {growth:.0f}%', ''
            return 0, f'订单温和增长 {growth:.0f}%', ''
        if t == 'down':
            flag = '需关注：订单萎缩'
        return 0, f'订单趋势：{t}', flag

    # 资本开支
    if label == 'capex':
        rev_latest = agg.get(max(agg.keys()), {}).get('total_revenue')
        cx_latest = clean[-1]
        ratio = cx_latest / rev_latest * 100 if (rev_latest and cx_latest) else None
        if t == 'up' and ratio and ratio >= THRESHOLDS['capex_ratio_strong']:
            return 1, f'积极扩产，capex/营收 {ratio:.1f}%', ''
        if t == 'down':
            flag = '需关注：企业在收缩投资'
        ratio_str = f'capex/营收 {ratio:.1f}%' if ratio else 'N/A'
        return 0, f'扩产信心一般，{ratio_str}', flag

    return 0, '', ''


def analyze(agg):
    """对照策略文档五大指标打分，输出红旗/绿旗"""
    years = sorted(agg.keys())

    rev_yoys   = [agg[y].get('revenue_yoy')   for y in years]
    profit_yoys = [agg[y].get('profit_yoy')   for y in years]
    margins    = [agg[y].get('gross_margin')   for y in years]
    cls        = [agg[y].get('total_cl')       for y in years]
    cxs        = [agg[y].get('total_capex')    for y in years]

    scores = {}
    scores['revenue_yoy']  = score_indicator('revenue_yoy',  rev_yoys,    agg)
    scores['profit_yoy']   = score_indicator('profit_yoy',   profit_yoys, agg)
    scores['gross_margin'] = score_indicator('gross_margin',  margins,     agg)
    scores['cl']           = score_indicator('cl',            cls,         agg)
    scores['capex']        = score_indicator('capex',         cxs,         agg)

    total_score = sum(s[0] for s in scores.values())
    flags = [s[2] for s in scores.values() if s[2]]

    return total_score, scores, flags


# ═══════════════════════════════════════
# 报告输出层
# ═══════════════════════════════════════

def fmt_pct(v):
    if v is None:
        return '   N/A  '
    arrow = '▲' if v > 0 else '▼'
    return f"{arrow}{abs(v):.1f}%"

def fmt_amt(v):
    if v is None:
        return 'N/A'
    if abs(v) >= 100:
        return f"{v:.0f}亿"
    if abs(v) >= 1:
        return f"{v:.2f}亿"
    return f"{v*100:.1f}千万"

def print_report(industry_name, agg, stocks_df):
    years = sorted(agg.keys())
    total_score, scores, red_flags = analyze(agg)

    print()
    print('=' * 66)
    print(f'  产业景气度报告：{industry_name}')
    print(f'  分析公司：{len(stocks_df)}家  |  数据周期：{years[0]}-{years[-1]}年')
    print('=' * 66)

    # 营收增速
    print('\n[指标1] 营收增速（行业平均 YoY）')
    for y in years:
        print(f"  {y}: {fmt_pct(agg[y].get('revenue_yoy')):>10}", end='')
    sc, sig, _ = scores['revenue_yoy']
    print(f"\n  评分: {'[+1]' if sc else '[ 0]'}  {sig}")

    # 净利润增速
    print('\n[指标2] 净利润增速（行业平均 YoY）')
    for y in years:
        print(f"  {y}: {fmt_pct(agg[y].get('profit_yoy')):>10}", end='')
    sc, sig, _ = scores['profit_yoy']
    print(f"\n  评分: {'[+1]' if sc else '[ 0]'}  {sig}")

    # 毛利率
    print('\n[指标3] 毛利率趋势（行业平均）')
    for y in years:
        v = agg[y].get('gross_margin')
        s = f"{v:.1f}%" if v is not None else 'N/A'
        print(f"  {y}: {s:>7}", end='')
    sc, sig, _ = scores['gross_margin']
    print(f"\n  评分: {'[+1]' if sc else '[ 0]'}  {sig}")
    print('  （上升=定价权=需求>供给  下降=价格战=供给过剩）')

    # 合同负债
    print('\n[指标4] 订单：合同负债+预收款（行业合计）')
    has_cl = any(agg[y].get('total_cl') for y in years)
    if has_cl:
        for y in years:
            print(f"  {y}: {fmt_amt(agg[y].get('total_cl')):>10}", end='')
        sc, sig, _ = scores['cl']
        print(f"\n  评分: {'[+1]' if sc else '[ 0]'}  {sig}")
        n = agg[years[-1]].get('cl_n', 0)
        print(f"  （注：{n}家公司有此数据，数值小可能是现货交易模式）")
    else:
        print('  无合同负债数据，该行业可能为现货/即期交付模式')
        print('  评分: [ 0]  数据不可用')

    # 资本开支
    print('\n[指标5] 资本开支趋势（行业合计）')
    has_cx = any(agg[y].get('total_capex') for y in years)
    if has_cx:
        for y in years:
            print(f"  {y}: {fmt_amt(agg[y].get('total_capex')):>10}", end='')
        sc, sig, _ = scores['capex']
        print(f"\n  评分: {'[+1]' if sc else '[ 0]'}  {sig}")
        print('  （增加=企业扩产信心  收缩=消化已有产能）')
    else:
        print('  资本开支数据不可用')
        print('  评分: [ 0]  数据不可用')

    # 综合评分
    print()
    print('─' * 66)
    print(f'  综合景气度：{total_score}/5 分')

    if total_score >= 4:
        verdict = '强景气 ★★★  产业处于上升周期，需求明显大于供给'
        verdict += '\n  → 是增长型黑洞，值得深入研究标的'
    elif total_score == 3:
        verdict = '温和景气 ★★  稳定增长，但驱动力有限'
        verdict += '\n  → 有增长但竞争激烈，选择龙头而非行业'
    elif total_score == 2:
        verdict = '景气一般 ★  信号混杂，需等待更多确认'
        verdict += '\n  → 观望为主，关注毛利率和订单变化'
    else:
        verdict = '景气偏弱  产能过剩或需求萎缩'
        verdict += '\n  → 是死亡型黑洞，避免布局'
    print(f'  {verdict}')

    # 红旗警告
    if red_flags:
        print()
        print('  [!] 风险警告：')
        for f in red_flags:
            print(f'      {f}')

    # 行业规模
    latest = years[-1]
    rev = agg[latest].get('total_revenue')
    profit = agg[latest].get('total_profit')
    if rev:
        n = agg[latest].get('n', 0)
        print(f'\n  {latest}年行业规模（{n}家合计）：')
        print(f'    营收：{fmt_amt(rev)}   净利润：{fmt_amt(profit)}')

    print('=' * 66)


# ═══════════════════════════════════════
# 入口
# ═══════════════════════════════════════

def main():
    if len(sys.argv) < 2:
        print('用法: python industry_research.py <行业名称>')
        print('例如: python industry_research.py 玻璃玻纤')
        print('      python industry_research.py 机械设备')
        print('      python industry_research.py 自动化设备')
        sys.exit(1)

    industry_name = sys.argv[1]
    print(f'\n开始分析产业：{industry_name}')
    print('获取行业成分股...')

    try:
        stocks_df = get_industry_stocks(industry_name)
    except Exception as e:
        print(f'获取成分股失败：{e}')
        sys.exit(1)

    print(f'找到 {len(stocks_df)} 家公司：')
    for _, r in stocks_df.iterrows():
        print(f'  {r["名称"]}（{r["代码"]}）')
    print('\n开始批量获取财务数据...\n')

    agg = aggregate(stocks_df)
    print_report(industry_name, agg, stocks_df)


if __name__ == '__main__':
    main()
