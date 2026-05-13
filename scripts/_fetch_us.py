#!/usr/bin/env python3
"""
美股 / 港股数据层 — 作为独立子进程运行
用法: python scripts/_fetch_us.py NVDA,AMD,META
输出: JSON list 到 stdout，进度到 stderr
代理: 走 VPN（不设 NO_PROXY）
"""
import json
import sys
import time
import io
from datetime import datetime, timedelta

# 只写 JSON 到 stdout，进度写 stderr
_stderr = sys.stderr
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import pandas as pd
import yfinance as yf


DELAY = 0.8  # yfinance 请求间隔（秒）


def _fetch_rev_history(ticker_obj) -> list:
    """近 3-4 年年报：营收增速 / 利润增速 / 毛利率"""
    try:
        fin = ticker_obj.financials
        if fin is None or fin.empty:
            return []
        rev_row = profit_row = cost_row = None
        for rn in fin.index:
            rns = str(rn).lower()
            if "total revenue" in rns:
                rev_row = fin.loc[rn]
            elif "net income" in rns and profit_row is None:
                profit_row = fin.loc[rn]
            elif "cost of revenue" in rns or "cost of goods" in rns:
                cost_row = fin.loc[rn]
        if rev_row is None:
            return []
        cols = sorted(rev_row.index, reverse=True)
        history = []
        for i, col in enumerate(cols[:-1]):
            prev = cols[i + 1]
            rc  = float(rev_row[col])    if not pd.isna(rev_row[col])    else None
            rp  = float(rev_row[prev])   if not pd.isna(rev_row[prev])   else None
            pc  = float(profit_row[col]) if profit_row is not None and not pd.isna(profit_row[col]) else None
            pp  = float(profit_row[prev])if profit_row is not None and not pd.isna(profit_row[prev])else None
            cc  = float(cost_row[col])   if cost_row  is not None and not pd.isna(cost_row[col])   else None
            rev_g    = round(rc / rp - 1, 4) if rc and rp and rp > 0 else None
            profit_g = round(pc / pp - 1, 4) if pc and pp and pp != 0 else None
            gm       = round((rc - cc) / rc, 4) if rc and cc and rc > 0 else None
            history.append({
                "year": f"FY{col.year}",
                "rev_growth": rev_g,
                "profit_growth": profit_g,
                "gross_margin": gm,
            })
            if len(history) >= 4:
                break
        return history
    except Exception:
        return []


def _fetch_capex(ticker_obj):
    """近 3 年资本开支趋势"""
    try:
        cf = ticker_obj.cashflow
        if cf is None or cf.empty:
            return None, []
        capex_row = None
        for rn in cf.index:
            if "capital expenditure" in str(rn).lower():
                capex_row = cf.loc[rn]
                break
        if capex_row is None:
            return None, []
        cols = sorted(capex_row.index, reverse=True)[:3]
        vals = []
        history = []
        for col in cols:
            if not pd.isna(capex_row[col]):
                v = abs(float(capex_row[col]))
                vals.append(v)
                history.append({"year": str(col.year), "capex_b": round(v / 1e9, 2)})
        if len(vals) < 2:
            return None, history
        trend = "increasing" if vals[0] > vals[-1] else ("decreasing" if vals[0] < vals[-1] else "stable")
        return trend, history
    except Exception:
        return None, []


def _fetch_insider(ticker_obj):
    """近 3 月内威净买卖"""
    try:
        txn = ticker_obj.insider_transactions
        if txn is None or txn.empty:
            return None, None
        cutoff = datetime.now() - timedelta(days=90)
        date_col = "Start Date" if "Start Date" in txn.columns else None
        if date_col:
            recent = txn[pd.to_datetime(txn[date_col], errors="coerce") >= cutoff]
        else:
            recent = txn
        bought = sold = 0.0
        for _, row in recent.iterrows():
            shares = float(row.get("Shares", 0) or 0)
            txn_type = str(row.get("Transaction", "")).lower()
            if any(k in txn_type for k in ("sale", "sell")):
                sold += shares
            elif any(k in txn_type for k in ("purchase", "buy", "acquisition")):
                bought += shares
        net = bought - sold
        signal = "buying" if net > 0 else ("selling" if net < 0 else "neutral")
        return signal, round(net / 1e6, 2)
    except Exception:
        return None, None


def _compute_gross_margin_from_financials(ticker_obj) -> float | None:
    """从财务报表计算毛利率（当 info.grossMargins 为 None 时的后备方案）"""
    try:
        fin = ticker_obj.financials
        if fin is None or fin.empty:
            return None
        rev_row = cost_row = None
        for rn in fin.index:
            rns = str(rn).lower()
            if "total revenue" in rns:
                rev_row = fin.loc[rn]
            elif "cost of revenue" in rns or "cost of goods" in rns:
                cost_row = fin.loc[rn]
        if rev_row is None or cost_row is None:
            return None
        cols = sorted(rev_row.index, reverse=True)
        for col in cols:
            rc = float(rev_row[col])  if not pd.isna(rev_row[col])  else None
            cc = float(cost_row[col]) if not pd.isna(cost_row[col]) else None
            if rc and cc and rc > 0:
                return round((rc - cc) / rc, 4)
        return None
    except Exception:
        return None


def fetch_one(ticker: str) -> dict:
    base = {
        "ticker": ticker, "name": ticker, "market": "HK" if ticker.endswith(".HK") else "US",
        "price": None, "mktcap_b": None,
        "rev_growth_yoy": None, "profit_growth_yoy": None,
        "fwd_rev_growth": None, "fwd_profit_growth": None,
        "rev_history": [], "gross_margin": None,
        "pe_trailing": None, "pe_forward": None, "peg": None,
        "from_52w_high_pct": None, "price_52w_low": None, "price_52w_high": None,
        "capex_history": [], "capex_trend": None,
        "analyst_target_mean": None, "analyst_count": None, "analyst_upside_pct": None,
        "insider_signal": None, "insider_net_3m_m": None,
        "profit_quality": False, "data_quality": "partial",
        "warnings": [], "fetch_error": None,
    }
    try:
        t = yf.Ticker(ticker)
        info = t.info
        if not info or "symbol" not in info:
            base["fetch_error"] = "yfinance 返回空数据"
            return base

        price = (info.get("currentPrice") or info.get("regularMarketPrice")
                 or info.get("previousClose"))
        mktcap = info.get("marketCap")
        hi52 = info.get("fiftyTwoWeekHigh")
        lo52 = info.get("fiftyTwoWeekLow")
        from_high = round(price / hi52 - 1, 4) if price and hi52 else None
        gross_margin = info.get("grossMargins")

        # 后备：从财务报表计算毛利率
        if gross_margin is None:
            gross_margin = _compute_gross_margin_from_financials(t)

        analyst_target = info.get("targetMeanPrice")
        analyst_count  = info.get("numberOfAnalystOpinions")
        analyst_upside = round(analyst_target / price - 1, 4) if analyst_target and price else None

        fwd_rev_growth    = info.get("revenueGrowth")
        fwd_profit_growth = info.get("earningsGrowth")

        rev_history    = _fetch_rev_history(t)
        capex_trend, capex_history = _fetch_capex(t)
        insider_signal, insider_net = _fetch_insider(t)

        rev_g    = rev_history[0]["rev_growth"]    if rev_history else None
        profit_g = rev_history[0]["profit_growth"] if rev_history else None
        profit_quality = (rev_g is not None and profit_g is not None and profit_g > rev_g)

        warnings = []
        if info.get("pegRatio") is None:   warnings.append("无PEG数据")
        if info.get("forwardPE") is None:  warnings.append("无ForwardPE")
        if rev_g is None:                  warnings.append("无营收增速")
        dq = "partial" if any(w in warnings for w in ["无PEG数据", "无营收增速"]) else "full"

        return {
            **base,
            "name":             info.get("longName") or info.get("shortName") or ticker,
            "price":            float(price) if price else None,
            "mktcap_b":         round(mktcap / 1e9, 1) if mktcap else None,
            "rev_growth_yoy":   rev_g,
            "profit_growth_yoy": profit_g,
            "fwd_rev_growth":   fwd_rev_growth,
            "fwd_profit_growth": fwd_profit_growth,
            "rev_history":      rev_history,
            "gross_margin":     gross_margin,
            "pe_trailing":      info.get("trailingPE"),
            "pe_forward":       info.get("forwardPE"),
            "peg":              info.get("pegRatio"),
            "from_52w_high_pct": from_high,
            "price_52w_low":    lo52,
            "price_52w_high":   hi52,
            "capex_history":    capex_history,
            "capex_trend":      capex_trend,
            "analyst_target_mean": analyst_target,
            "analyst_count":    analyst_count,
            "analyst_upside_pct": analyst_upside,
            "insider_signal":   insider_signal,
            "insider_net_3m_m": insider_net,
            "profit_quality":   profit_quality,
            "data_quality":     dq,
            "warnings":         warnings,
            "fetch_error":      None,
        }
    except Exception as e:
        base["fetch_error"] = str(e)[:200]
        return base


def main():
    if len(sys.argv) < 2:
        print("用法: python _fetch_us.py NVDA,AMD,META", file=_stderr)
        sys.exit(1)
    tickers = [t.strip().upper() for t in sys.argv[1].split(",") if t.strip()]
    results = []
    for i, ticker in enumerate(tickers):
        print(f"  [{i+1}/{len(tickers)}] {ticker} ...", file=_stderr, flush=True)
        data = fetch_one(ticker)
        results.append(data)
        if i < len(tickers) - 1:
            time.sleep(DELAY)
    print(json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
