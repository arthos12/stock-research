#!/usr/bin/env python3
"""A股基本面投研分析 - 读取 stocks_config.py 中的股票，输出分析报告"""
import os
import sys
sys.path.insert(0, 'D:/project')
import pandas as pd
import akshare as ak
from stocks_config import STOCKS

os.environ['NO_PROXY'] = '*'

# ───────────────────────── 数据获取 ─────────────────────────

def get_financial_reports(code: str):
    """获取三大财务报表（新浪财经）"""
    prefix = f"sh{code}" if code.startswith('6') else f"sz{code}"
    income    = ak.stock_financial_report_sina(stock=prefix, symbol="利润表")
    balance   = ak.stock_financial_report_sina(stock=prefix, symbol="资产负债表")
    cashflow  = ak.stock_financial_report_sina(stock=prefix, symbol="现金流量表")
    return income, balance, cashflow


def get_valuation(code: str):
    """获取实时估值数据（PE/PB/市值）"""
    try:
        df = ak.stock_individual_info_em(symbol=code)
        # 返回 key-value 格式，转成字典
        result = dict(zip(df.iloc[:, 0], df.iloc[:, 1]))
        return result
    except Exception:
        return {}


def get_hist_price(code: str):
    """获取近 1 年日线行情，用于计算均价等"""
    try:
        df = ak.stock_zh_a_hist(
            symbol=code, period="daily",
            start_date="20240101", end_date="20260430",
            adjust="qfq"
        )
        return df
    except Exception:
        return None

# ───────────────────────── 指标计算 ─────────────────────────

def safe_float(val):
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def calc_metrics(income, balance, cashflow):
    """从三大报表计算关键财务指标（取最新一期年报）"""
    # 找最新一期年报（报告日以 1231 结尾）
    def latest_annual(df):
        col = '报告日' if '报告日' in df.columns else df.columns[0]
        annual = df[df[col].astype(str).str.endswith('1231')]
        return annual.iloc[0] if len(annual) > 0 else df.iloc[0]

    inc = latest_annual(income)
    bal = latest_annual(balance)
    cf  = latest_annual(cashflow)

    report_date = inc.get('报告日', '未知')

    # 利润表
    revenue        = safe_float(inc.get('营业总收入'))
    gross_profit   = safe_float(inc.get('毛利润'))
    op_profit      = safe_float(inc.get('营业利润'))
    net_profit     = safe_float(inc.get('归属于母公司所有者的净利润'))
    core_profit    = safe_float(inc.get('扣除非经常性损益后的净利润'))
    cost_of_sales  = safe_float(inc.get('营业总成本'))

    # 如果没有独立毛利润字段，用收入减成本估算
    if gross_profit is None and revenue and cost_of_sales:
        gross_profit = revenue - cost_of_sales

    # 资产负债表
    total_assets   = safe_float(bal.get('资产合计'))
    total_liab     = safe_float(bal.get('负债合计'))
    equity         = safe_float(bal.get('归属于母公司股东权益合计'))
    if equity is None:
        equity = safe_float(bal.get('股东权益合计'))

    # 现金流量表
    ocf = safe_float(cf.get('经营活动产生的现金流量净额'))

    # 计算比率
    gross_margin    = gross_profit / revenue * 100   if (gross_profit and revenue) else None
    net_margin      = net_profit   / revenue * 100   if (net_profit   and revenue) else None
    roe             = net_profit   / equity  * 100   if (net_profit   and equity)  else None
    debt_ratio      = total_liab   / total_assets * 100 if (total_liab and total_assets) else None
    ocf_ratio       = ocf / net_profit * 100         if (ocf and net_profit)        else None

    return {
        "report_date":   report_date,
        "revenue":       revenue,
        "gross_profit":  gross_profit,
        "net_profit":    net_profit,
        "core_profit":   core_profit,
        "op_profit":     op_profit,
        "total_assets":  total_assets,
        "total_liab":    total_liab,
        "equity":        equity,
        "ocf":           ocf,
        "gross_margin":  gross_margin,
        "net_margin":    net_margin,
        "roe":           roe,
        "debt_ratio":    debt_ratio,
        "ocf_ratio":     ocf_ratio,
    }


def multi_year_trend(income):
    """计算近 3 年营收和净利润同比增长率"""
    col = '报告日' if '报告日' in income.columns else income.columns[0]
    annual = income[income[col].astype(str).str.endswith('1231')].head(4)
    rows = []
    for _, row in annual.iterrows():
        rows.append({
            "year":       str(row.get(col))[:4],
            "revenue":    safe_float(row.get('营业总收入')),
            "net_profit": safe_float(row.get('归属于母公司所有者的净利润')),
        })
    trends = []
    for i in range(len(rows) - 1):
        cur, prev = rows[i], rows[i + 1]
        rev_growth = (cur['revenue'] / prev['revenue'] - 1) * 100 if (cur['revenue'] and prev['revenue']) else None
        np_growth  = (cur['net_profit'] / prev['net_profit'] - 1) * 100 if (cur['net_profit'] and prev['net_profit']) else None
        trends.append({"year": cur['year'], "revenue_yoy": rev_growth, "net_profit_yoy": np_growth})
    return trends

# ───────────────────────── 评分 ─────────────────────────

def score_stock(m, val_dict):
    """简单评分：每项达标 +1 分，满分 8 分"""
    score, notes = 0, []

    def check(val, threshold, label, unit='%', higher_better=True):
        nonlocal score
        if val is None:
            notes.append(f"  - {label} 数据不可用")
            return
        passed = (val > threshold) if higher_better else (val < threshold)
        tag = "[OK]" if passed else "[X]"
        direction = ">" if higher_better else "<"
        if passed:
            score += 1
        notes.append(f"  {tag} {label}: {val:.1f}{unit}（基准 {direction}{threshold}{unit}）")

    check(m['gross_margin'], 30,  "毛利率")
    check(m['net_margin'],   10,  "净利率")
    check(m['roe'],          15,  "ROE")
    check(m['debt_ratio'],   60,  "资产负债率", higher_better=False)
    check(m['ocf_ratio'],    80,  "现金/净利润", unit='%')

    # PE 估值
    pe_str = val_dict.get('市盈率-动态') or val_dict.get('市盈率') or ''
    try:
        pe = float(str(pe_str).replace(',', ''))
        if 0 < pe < 25:
            score += 1
            notes.append(f"  [OK] PE: {pe:.1f}x (< 25x)")
        else:
            notes.append(f"  [X]  PE: {pe:.1f}x (偏高或异常)")
    except (ValueError, TypeError):
        notes.append("  - PE 数据不可用")

    # PB
    pb_str = val_dict.get('市净率') or ''
    try:
        pb = float(str(pb_str).replace(',', ''))
        if pb < 5:
            score += 1
            notes.append(f"  [OK] PB: {pb:.1f}x (< 5x)")
        else:
            notes.append(f"  [X]  PB: {pb:.1f}x (偏高)")
    except (ValueError, TypeError):
        notes.append("  - PB 数据不可用")

    # 盈利质量
    if m['core_profit'] and m['net_profit']:
        ratio = m['core_profit'] / m['net_profit']
        if ratio > 0.8:
            score += 1
            notes.append(f"  ✓ 扣非/净利润: {ratio:.0%}（盈利质量好）")
        else:
            notes.append(f"  ✗ 扣非/净利润: {ratio:.0%}（非经常性收益占比高）")

    return score, notes

# ───────────────────────── 报告输出 ─────────────────────────

def fmt(val, unit='亿', decimals=2):
    if val is None:
        return "N/A"
    divisor = 1e8 if unit == '亿' else (1e6 if unit == '百万' else 1)
    return f"{val / divisor:.{decimals}f} {unit}"


def print_report(name, code, m, val_dict, trends):
    pe_str = val_dict.get('市盈率-动态') or val_dict.get('市盈率') or 'N/A'
    pb_str = val_dict.get('市净率') or 'N/A'
    cap_str = val_dict.get('总市值') or 'N/A'

    score, notes = score_stock(m, val_dict)

    print("=" * 58)
    print(f"  {name}（{code}）  报告期：{m['report_date']}")
    print("=" * 58)

    print("\n【规模】")
    print(f"  总市值:   {cap_str}")
    print(f"  总资产:   {fmt(m['total_assets'])}")
    print(f"  净资产:   {fmt(m['equity'])}")

    gm  = f"{m['gross_margin']:.1f}%" if m['gross_margin'] is not None else 'N/A'
    nm  = f"{m['net_margin']:.1f}%"   if m['net_margin']   is not None else 'N/A'
    roe = f"{m['roe']:.1f}%"          if m['roe']          is not None else 'N/A'
    dr  = f"{m['debt_ratio']:.1f}%"   if m['debt_ratio']   is not None else 'N/A'
    cr  = f"{m['ocf_ratio']:.0f}%"    if m['ocf_ratio']    is not None else 'N/A'

    print("\n【盈利】")
    print(f"  营业收入: {fmt(m['revenue'])}")
    print(f"  净利润:   {fmt(m['net_profit'])}")
    print(f"  扣非净利: {fmt(m['core_profit'])}")
    print(f"  毛利率:   {gm}")
    print(f"  净利率:   {nm}")
    print(f"  ROE:      {roe}")

    print("\n【现金流】")
    print(f"  经营现金流: {fmt(m['ocf'])}")
    print(f"  现金/净利润: {cr}")

    print("\n【负债】")
    print(f"  负债合计:   {fmt(m['total_liab'])}")
    print(f"  资产负债率: {dr}")

    print("\n【估值】")
    print(f"  PE（动态）: {pe_str}")
    print(f"  PB:         {pb_str}")

    if trends:
        print("\n【营收/净利润增速（近年）】")
        for t in trends:
            rev = f"{t['revenue_yoy']:+.1f}%" if t['revenue_yoy'] is not None else "N/A"
            np  = f"{t['net_profit_yoy']:+.1f}%" if t['net_profit_yoy'] is not None else "N/A"
            print(f"  {t['year']}年:  营收 {rev}，净利润 {np}")

    print(f"\n【综合评分】{score}/8 分")
    for n in notes:
        print(n)
    print()

# ───────────────────────── 主程序 ─────────────────────────

def analyze_stock(name, code):
    print(f"\n正在获取 {name}（{code}）数据...", flush=True)
    try:
        income, balance, cashflow = get_financial_reports(code)
    except Exception as e:
        print(f"  财务报表获取失败：{e}")
        return

    try:
        m = calc_metrics(income, balance, cashflow)
    except Exception as e:
        print(f"  指标计算失败：{e}")
        return

    try:
        trends = multi_year_trend(income)
    except Exception:
        trends = []

    val_dict = get_valuation(code)
    print_report(name, code, m, val_dict, trends)


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else None

    if target:
        if target in STOCKS:
            analyze_stock(target, STOCKS[target])
        elif target in STOCKS.values():
            name = next(k for k, v in STOCKS.items() if v == target)
            analyze_stock(name, target)
        else:
            print(f"未找到 {target}，请检查 stocks_config.py")
    else:
        for name, code in STOCKS.items():
            analyze_stock(name, code)
