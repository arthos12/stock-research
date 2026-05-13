#!/usr/bin/env python3
"""
A 股数据层 — 作为独立子进程运行
用法: python scripts/_fetch_a.py 300308,300394
输出: JSON list 到 stdout，进度到 stderr
代理: 设置 NO_PROXY='*'（新浪国内直连）
"""
import io
import json
import os
import sys
import time
from datetime import datetime, timedelta

os.environ["NO_PROXY"] = "*"
_stderr = sys.stderr
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import akshare as ak
import pandas as pd

DELAY = 0.8
YEARS_BACK = 4


def _prefix(code: str) -> str:
    return f"sh{code}" if code.startswith(("6", "9")) else f"sz{code}"


def _find_col(columns, keywords):
    for kw in keywords:
        if kw in columns:
            return kw
        for c in columns:
            if kw in c:
                return c
    return None


def _num(val):
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _find_same_period(rows, period_str: str, offset_years: int = -1):
    """Find row with same period pattern (e.g. 0331=Q1, 0630=Q2) but N years apart.
    Returns index in rows, or None."""
    if len(period_str) < 8:
        return None
    mmdd = period_str[4:8]  # e.g. "0331", "0630", "0930", "1231"
    target_year = int(period_str[:4]) + offset_years
    target = f"{target_year}{mmdd}"
    for i, row in rows.iterrows():
        if str(row.iloc[0]) == target:
            return i
    return None


def _period_to_label(period_str: str) -> str:
    """Convert '20250630' → '2025H1' / '2025Q2' / '2025'"""
    if len(period_str) < 8:
        return period_str[:4]
    mmdd = period_str[4:8]
    if mmdd == "1231": return f"{period_str[:4]}FY"
    if mmdd == "0930": return f"{period_str[:4]}Q3"
    if mmdd == "0630": return f"{period_str[:4]}H1"
    if mmdd == "0331": return f"{period_str[:4]}Q1"
    return period_str[:8]


def _fetch_financials(code: str):
    """
    返回 (metrics_latest, rev_history, capex_history)
    使用最新季报数据（不再仅限年报），YoY 对比同季度数据
    """
    prefix = _prefix(code)
    empty_metrics = {
        "rev_growth_yoy": None, "rev_growth_qoq": None,
        "profit_growth_yoy": None, "profit_growth_qoq": None,
        "gross_margin": None, "net_margin": None, "roe": None,
        "revenue_latest": None, "profit_latest": None,
        "report_period": None, "warnings": [],
    }
    try:
        income  = ak.stock_financial_report_sina(stock=prefix, symbol="利润表")
        balance = ak.stock_financial_report_sina(stock=prefix, symbol="资产负债表")
        cashflow= ak.stock_financial_report_sina(stock=prefix, symbol="现金流量表")
    except Exception as e:
        empty_metrics["warnings"].append(f"财报API失败:{e}")
        return empty_metrics, [], []

    # 取所有报告期（不再过滤年报），按日期排序
    inc = income.sort_values(by=income.columns[0], ascending=True).reset_index(drop=True)
    bal = balance.reset_index(drop=True)
    cf  = cashflow.sort_values(by=cashflow.columns[0], ascending=True).reset_index(drop=True)

    if inc.empty:
        empty_metrics["warnings"].append("无财报数据")
        return empty_metrics, [], []

    # 找最新一期（按 sort 后最后一行）
    latest_idx = len(inc) - 1
    latest_period = str(inc.iloc[latest_idx].iloc[0])

    metrics = dict(empty_metrics)
    warnings = []

    rev_col    = _find_col(income.columns, ["营业总收入", "营业收入"])
    cost_col   = _find_col(income.columns, ["营业成本", "营业总成本"])
    profit_col = _find_col(income.columns, ["归属于母公司所有者的净利润", "净利润", "归属于上市公司股东的净利润"])
    equity_col = _find_col(balance.columns, ["归属于母公司股东权益合计", "所有者权益合计"])
    capex_col  = _find_col(cashflow.columns, ["购建固定资产、无形资产和其他长期资产支付的现金", "购置固定资产"])

    # 报告期标签
    metrics["report_period"] = _period_to_label(latest_period)

    # 营收增速 — 对比去年同季度 (YoY)
    same_q_last_year = _find_same_period(inc, latest_period, -1)
    prev_row = latest_idx - 1

    if rev_col and rev_col in inc.columns:
        r0 = _num(inc.iloc[latest_idx].get(rev_col))
        metrics["revenue_latest"] = r0
        # YoY
        if same_q_last_year is not None:
            ry = _num(inc.iloc[same_q_last_year].get(rev_col))
            if r0 and ry and ry > 0:
                metrics["rev_growth_yoy"] = round(r0 / ry - 1, 4)
        # QoQ
        if prev_row >= 0:
            rq = _num(inc.iloc[prev_row].get(rev_col))
            if r0 and rq and rq > 0:
                metrics["rev_growth_qoq"] = round(r0 / rq - 1, 4)

    # 利润增速 — 对比去年同季度 (YoY)
    if profit_col and profit_col in inc.columns:
        n0 = _num(inc.iloc[latest_idx].get(profit_col))
        metrics["profit_latest"] = n0
        # YoY
        if same_q_last_year is not None:
            ny = _num(inc.iloc[same_q_last_year].get(profit_col))
            if n0 is not None and ny is not None and ny > 0:
                metrics["profit_growth_yoy"] = round(n0 / ny - 1, 4)
            elif n0 is not None and ny is not None and ny < 0 and n0 > 0:
                warnings.append("扭亏为盈（增速无意义）")
            elif n0 is not None and n0 < 0:
                warnings.append("亏损阶段（确认是否为投入期）")
        # QoQ
        if prev_row >= 0:
            nq = _num(inc.iloc[prev_row].get(profit_col))
            if n0 is not None and nq is not None and nq > 0:
                metrics["profit_growth_qoq"] = round(n0 / nq - 1, 4)

    # 毛利率
    if rev_col and cost_col and rev_col in inc.columns and cost_col in inc.columns:
        rev  = _num(inc.iloc[latest_idx].get(rev_col))
        cost = _num(inc.iloc[latest_idx].get(cost_col))
        if rev and cost and rev > 0:
            metrics["gross_margin"] = round((rev - cost) / rev, 4)

    # 净利率 / ROE（用最新一期）
    if metrics["revenue_latest"] and metrics["profit_latest"] and metrics["revenue_latest"] > 0:
        metrics["net_margin"] = round(metrics["profit_latest"] / metrics["revenue_latest"], 4)
    if not bal.empty and equity_col and equity_col in bal.columns:
        eq = _num(bal.iloc[0].get(equity_col))
        if eq and metrics["profit_latest"]:
            metrics["roe"] = round(metrics["profit_latest"] / eq, 4)

    metrics["warnings"] = warnings

    # 历史（近6期，每期对比去年同季度）
    rev_history = []
    n_periods = min(8, len(inc))
    for i in range(n_periods):
        period_str = str(inc.iloc[len(inc) - 1 - i].iloc[0])
        r_curr = _num(inc.iloc[len(inc) - 1 - i].get(rev_col)) if rev_col else None
        p_curr = _num(inc.iloc[len(inc) - 1 - i].get(profit_col)) if profit_col else None
        c_curr = _num(inc.iloc[len(inc) - 1 - i].get(cost_col)) if cost_col else None

        # YoY: find same period 1 year ago
        yoy_idx = _find_same_period(inc, period_str, -1)
        rg = None
        pg = None
        if yoy_idx is not None:
            r_prev = _num(inc.iloc[yoy_idx].get(rev_col)) if rev_col else None
            p_prev = _num(inc.iloc[yoy_idx].get(profit_col)) if profit_col else None
            rg = round(r_curr / r_prev - 1, 4) if r_curr and r_prev and r_prev > 0 else None
            pg = round(p_curr / p_prev - 1, 4) if p_curr and p_prev and p_prev > 0 else None
        gm = round((r_curr - c_curr) / r_curr, 4) if r_curr and c_curr and r_curr > 0 else None
        rev_history.append({
            "year": _period_to_label(period_str),
            "rev_growth": rg,
            "profit_growth": pg,
            "gross_margin": gm,
        })

    # Capex 历史（年报的 capex_x 列）
    capex_history = []
    if capex_col and capex_col in cf.columns and not cf.empty:
        for i in range(min(3, len(cf))):
            period_str = str(cf.iloc[len(cf) - 1 - i].iloc[0])
            v = _num(cf.iloc[len(cf) - 1 - i].get(capex_col))
            if v is not None:
                capex_history.append({"year": period_str[:8], "capex_b": round(abs(v) / 1e8, 2)})  # 亿元

    return metrics, rev_history, capex_history


def _capex_trend(capex_history: list) -> str:
    if len(capex_history) < 2:
        return None
    vals = [h["capex_b"] for h in capex_history]
    if vals[0] > vals[-1]: return "increasing"
    if vals[0] < vals[-1]: return "decreasing"
    return "stable"


def _fetch_price(code: str) -> dict:
    """新浪日线获取最新价格 + PE/PB + 52周高低"""
    prefix = _prefix(code)
    result = {"price": None, "pe_trailing": None, "pb": None, "mktcap_b": None,
              "name": code, "from_52w_high_pct": None, "price_52w_low": None, "price_52w_high": None}
    try:
        end   = datetime.now().strftime("%Y%m%d")
        start = (datetime.now() - timedelta(days=380)).strftime("%Y%m%d")
        hist  = ak.stock_zh_a_daily(symbol=f"{prefix}", start_date=start, end_date=end)
        if hist is None or hist.empty:
            return result
        close_col = "close" if "close" in hist.columns else "收盘"
        high_col  = "high"  if "high"  in hist.columns else "最高"
        low_col   = "low"   if "low"   in hist.columns else "最低"
        latest = hist.iloc[-1]
        result["price"]          = float(latest.get(close_col, 0)) or None
        result["price_52w_high"] = float(hist[high_col].max())
        result["price_52w_low"]  = float(hist[low_col].min())
        if result["price"] and result["price_52w_high"]:
            result["from_52w_high_pct"] = round(result["price"] / result["price_52w_high"] - 1, 4)
        # Save daily DataFrame for kline computation
        result["_daily_df"] = hist.copy()
    except Exception:
        pass

    # 尝试 yfinance 补充 PE/PB（函数内 import，不影响 akshare）
    try:
        import yfinance as yf
        suffix = ".SS" if code.startswith(("6", "9")) else ".SZ"
        t = yf.Ticker(f"{code}{suffix}")
        info = t.info
        result["pe_trailing"] = info.get("trailingPE")
        result["pb"]          = info.get("priceToBook")
        mktcap = info.get("marketCap")
        if mktcap:
            result["mktcap_b"] = round(mktcap / 1e9, 1)
        if info.get("longName") or info.get("shortName"):
            result["name"] = info.get("longName") or info.get("shortName")
    except Exception:
        pass

    return result


def fetch_one(code: str) -> dict:
    base = {
        "ticker": code, "name": code, "market": "A",
        "price": None, "mktcap_b": None,
        "rev_growth_yoy": None, "rev_growth_qoq": None,
        "profit_growth_yoy": None, "profit_growth_qoq": None,
        "fwd_rev_growth": None, "fwd_profit_growth": None,
        "rev_history": [], "gross_margin": None,
        "pe_trailing": None, "pe_forward": None, "peg": None,
        "from_52w_high_pct": None, "price_52w_low": None, "price_52w_high": None,
        "capex_history": [], "capex_trend": None,
        "analyst_target_mean": None, "analyst_count": None, "analyst_upside_pct": None,
        "insider_signal": None, "insider_net_3m_m": None,
        "profit_quality": False, "data_quality": "partial",
        "warnings": [], "fetch_error": None,
        "report_period": None, "sector": None,
    }
    try:
        metrics, rev_history, capex_history = _fetch_financials(code)
        price_data = _fetch_price(code)

        # Compute K-line indicators from daily data
        daily_df = price_data.pop("_daily_df", None)
        kline = None
        if daily_df is not None and not daily_df.empty:
            sys.path.insert(0, "D:/project/scripts")
            from _kline import compute_kline
            kline = compute_kline(daily_df, price_data.get("price"))

        rev_g    = metrics.get("rev_growth_yoy")
        profit_g = metrics.get("profit_growth_yoy")
        profit_quality = (rev_g is not None and profit_g is not None and profit_g > rev_g)

        capex_trend = _capex_trend(capex_history)

        dq = "partial" if rev_g is None else "full"

        return {
            **base,
            "name":             price_data.get("name", code),
            "price":            price_data.get("price"),
            "mktcap_b":         price_data.get("mktcap_b"),
            "rev_growth_yoy":   rev_g,
            "rev_growth_qoq":   metrics.get("rev_growth_qoq"),
            "profit_growth_yoy": profit_g,
            "profit_growth_qoq": metrics.get("profit_growth_qoq"),
            "rev_history":      rev_history,
            "gross_margin":     metrics.get("gross_margin"),
            "pe_trailing":      price_data.get("pe_trailing"),
            "from_52w_high_pct": price_data.get("from_52w_high_pct"),
            "price_52w_low":    price_data.get("price_52w_low"),
            "price_52w_high":   price_data.get("price_52w_high"),
            "capex_history":    capex_history,
            "capex_trend":      capex_trend,
            "profit_quality":   profit_quality,
            "data_quality":     dq,
            "warnings":         metrics.get("warnings", []),
            "fetch_error":      None,
            "report_period":    metrics.get("report_period"),
            "kline":            kline,
        }
    except Exception as e:
        base["fetch_error"] = str(e)[:200]
        return base


def main():
    if len(sys.argv) < 2:
        print("用法: python _fetch_a.py 300308,300394", file=_stderr)
        sys.exit(1)
    codes = [c.strip() for c in sys.argv[1].split(",") if c.strip()]
    results = []
    for i, code in enumerate(codes):
        print(f"  [{i+1}/{len(codes)}] {code} ...", file=_stderr, flush=True)
        data = fetch_one(code)
        results.append(data)
        if i < len(codes) - 1:
            time.sleep(DELAY)
    print(json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
