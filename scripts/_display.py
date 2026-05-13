#!/usr/bin/env python3
"""格式化输出 — 两层报告：排名总表 + 逐股详情（季报版）"""
from datetime import datetime


def _fmt_pct(v, digits=0):
    if v is None: return "N/A"
    sign = "+" if v >= 0 else ""
    return f"{sign}{v*100:.{digits}f}%"


def _fmt_price(v, currency="$"):
    if v is None: return "N/A"
    if v >= 1000: return f"{currency}{v:,.0f}"
    if v >= 10:   return f"{currency}{v:.2f}"
    return f"{currency}{v:.3f}"


def _fmt_peg(v):
    if v is None: return " N/A"
    return f"{v:.2f}"


def _trend_arrow(trend):
    return {"increasing": "+", "decreasing": "-", "stable": "="}.get(trend or "", "N/A")


_KLINE_SIGNAL_LABELS = {
    "golden_cross": "GOLDEN CROSS",
    "death_cross":  "DEATH CROSS",
    "bullish":      "bullish",
    "bearish":      "bearish",
    "overbought":   "OVERBOUGHT",
    "oversold":     "OVERSOLD",
    "uptrend":      "UP",
    "downtrend":    "DOWN",
    "sideways":     "SIDEWAYS",
    "extreme_volume": "HIGH Vol",
    "high_volume":  "high vol",
    "normal":       "normal",
    "low_volume":   "low vol",
}


def print_kline(k: dict, currency="$"):
    """K线技术指标"""
    if not k or not k.get("price"):
        return
    print("Technical Indicators (1-year daily)")

    # MA line
    ma_str = ""
    for key, label in [("ma20", "MA20"), ("ma60", "MA60"), ("ma120", "MA120")]:
        if k.get(key):
            delta = k["price"] / k[key] - 1
            sign = "+" if delta >= 0 else ""
            ma_str += f"  {label}: {currency}{k[key]:.2f} ({sign}{delta*100:.1f}%)"
    if ma_str:
        print(f" {ma_str}")
    if k.get("ma_position"):
        print(f"  Position: {k['ma_position']}")

    # MACD
    if k.get("macd_dif") is not None:
        sig = _KLINE_SIGNAL_LABELS.get(k.get("macd_signal", ""), k.get("macd_signal", ""))
        print(f"  MACD: DIF={k['macd_dif']:.4f}  DEA={k['macd_dea']:.4f}  Hist={k['macd_hist']:.4f}  [{sig}]")

    # RSI
    if k.get("rsi14") is not None:
        sig = _KLINE_SIGNAL_LABELS.get(k.get("rsi_signal", ""), "")
        print(f"  RSI(14): {k['rsi14']:.1f}  [{sig}]")

    # Bollinger
    if k.get("boll_upper"):
        print(f"  Bollinger(20,2): Upper={currency}{k['boll_upper']:.2f}  Mid={currency}{k['boll_mid']:.2f}  Lower={currency}{k['boll_lower']:.2f}")
        if k.get("boll_pct_b") is not None:
            print(f"  %B: {k['boll_pct_b']*100:.1f}%  [{k.get('boll_position','')}]")

    # Volume
    if k.get("vol_ratio") is not None:
        sig = _KLINE_SIGNAL_LABELS.get(k.get("vol_signal", ""), "")
        print(f"  Vol Ratio(5d/20d): {k['vol_ratio']:.2f}x  [{sig}]")

    # Trend
    trend = k.get("trend", "")
    pct_20d = k.get("pct_20d")
    label = _KLINE_SIGNAL_LABELS.get(trend, trend)
    if pct_20d is not None:
        sign = "+" if pct_20d >= 0 else ""
        print(f"  Trend: {label}  (20d: {sign}{pct_20d*100:.1f}%)")
    else:
        print(f"  Trend: {label}")
    print()


def print_summary_table(scored_stocks: list[dict]):
    """第 1 层：排名总表（含赛道列）"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    print()
    print(f"= Stock Scoring Summary ({now})")
    print("=" * 110)
    header = (f"{'#':>3} {'Ticker':<8} {'Sector':<10} {'Company':<12} {'Grade':<8} {'Score':>5}  "
              f"{'PEG':>5}  {'Rev_G':>7}  {'Prf_G':>7}  {'Margin':>7}  "
              f"{'52wPos':>7}  {'PEGFair':>9}  {'Analyst':>8}")
    print(header)
    print("-" * 110)

    for i, s in enumerate(scored_stocks, 1):
        ticker = s["ticker"]
        sector = (s.get("sector") or "-")[:10]
        name   = (s.get("name") or ticker)[:10]
        grade  = s.get("grade", "?")
        score  = s.get("score", 0)
        peg    = _fmt_peg(s.get("peg"))
        rev_g  = _fmt_pct(s.get("rev_growth_yoy"))
        profit_g = _fmt_pct(s.get("profit_growth_yoy"))
        gm     = _fmt_pct(s.get("gross_margin"))
        hi_dist = _fmt_pct(s.get("from_52w_high_pct"), 1)
        peg_up = _fmt_pct(s.get("peg_upside_pct"), 0)
        ana_up = _fmt_pct(s.get("analyst_upside_pct"), 0)

        has_warn = bool(s.get("warnings"))
        warn_sym = "!" if has_warn else " "

        row = (f"{i:>3} {ticker:<8} {sector:<10} {name+warn_sym:<12} {grade:<8} {score:>5.1f}  "
               f"{peg:>5}  {rev_g:>7}  {profit_g:>7}  {gm:>7}  "
               f"{hi_dist:>7}  {peg_up:>9}  {ana_up:>8}")
        print(row)

        for w in s.get("warnings", []):
            print(f"     {'':8} ! {w}")

    print("=" * 110)
    print()


def print_detail(s: dict):
    """第 2 层：单只股票详情（季报版）"""
    ticker = s["ticker"]
    name   = s.get("name") or ticker
    price  = _fmt_price(s.get("price"), "$" if s.get("market") != "A" else "Y")
    now    = datetime.now().strftime("%Y-%m-%d")
    currency = "$" if s.get("market") != "A" else "Y"
    sector = s.get("sector", "-")
    report_period = s.get("report_period", "")

    print(f"{'-'*60}")
    print(f"{ticker}  {name}  {price}  ({now})")
    print(f"{'Sector:':>8} {sector}  {'Period:':>8} {report_period}  {'Market:':>8} {s.get('market','?')}")
    print(f"{'-'*60}")

    # Business growth (quarterly reports)
    history = s.get("rev_history") or []
    if history:
        print("Revenue & Profit Growth (quarterly reports, recent periods)")
        years = [h["year"] for h in history]
        rev_gs   = [_fmt_pct(h.get("rev_growth")) for h in history]
        profit_gs= [_fmt_pct(h.get("profit_growth")) for h in history]
        gms      = [_fmt_pct(h.get("gross_margin")) for h in history]
        col_w = 9
        print(f"  {'Period':<8} " + "  ".join(f"{y:>{col_w}}" for y in years))
        print(f"  {'Rev_G':<8} " + "  ".join(f"{v:>{col_w}}" for v in rev_gs))
        print(f"  {'Prf_G':<8} " + "  ".join(f"{v:>{col_w}}" for v in profit_gs))
        print(f"  {'Margin':<8} " + "  ".join(f"{v:>{col_w}}" for v in gms))
        rev_latest = s.get("rev_growth_yoy")
        if rev_latest is not None:
            rev_qoq = s.get("rev_growth_qoq")
            label = "accelerating" if rev_latest > 0.15 else ("slowing" if rev_latest < 0.05 else "moderate")
            print(f"  -> YoY: {_fmt_pct(rev_latest)}  QoQ: {_fmt_pct(rev_qoq)}  {label}")
        print()

    # Capex
    capex_history = s.get("capex_history") or []
    if capex_history:
        print("Capex Trend (expansion signal)")
        unit = "Y bn" if s.get("market") == "A" else "B USD"
        parts = " -> ".join(f"{h['year']}: {currency}{h['capex_b']}{unit}" for h in capex_history)
        trend = _trend_arrow(s.get("capex_trend"))
        print(f"  {parts}  {trend}")
        print()

    # Valuation
    pe_t = s.get("pe_trailing")
    pe_f = s.get("pe_forward")
    peg  = s.get("peg")
    print("Valuation")
    pe_str = f"Trailing PE: {pe_t:.1f}x  " if pe_t else ""
    fpe_str = f"Forward PE: {pe_f:.1f}x  " if pe_f else ""
    peg_str = f"PEG: {peg:.2f}" if peg else "PEG: N/A"
    print(f"  {pe_str}{fpe_str}{peg_str}")
    mktcap = s.get("mktcap_b")
    if mktcap:
        unit = "Y bn" if s.get("market") == "A" else "B USD"
        print(f"  MktCap: {currency}{mktcap:.1f}{unit}")
    if peg and s.get("price"):
        fair = s["price"] / peg
        upside = s.get("peg_upside_pct")
        print(f"  [PEG=1 fair price] {_fmt_price(fair, currency)}  current {_fmt_price(s['price'], currency)} -> upside {_fmt_pct(upside, 0)}")
    analyst_target = s.get("analyst_target_mean")
    analyst_count  = s.get("analyst_count")
    analyst_upside = s.get("analyst_upside_pct")
    if analyst_target:
        print(f"  [Analyst target] {_fmt_price(analyst_target, currency)} avg ({analyst_count} analysts) -> upside {_fmt_pct(analyst_upside, 0)}")
    print()

    # K-line technical
    print_kline(s.get("kline"), currency)

    # Market expectations (US only)
    fwd_rev    = s.get("fwd_rev_growth")
    fwd_profit = s.get("fwd_profit_growth")
    rev_yoy    = s.get("rev_growth_yoy")
    if fwd_rev is not None:
        print("Market Expectations (Analyst)")
        print(f"  Fwd rev growth: {_fmt_pct(fwd_rev)}  Fwd profit growth: {_fmt_pct(fwd_profit)}")
        if rev_yoy is not None and fwd_rev is not None:
            diff = rev_yoy - fwd_rev
            label = "market conservative" if diff > 0.05 else ("market optimistic" if diff < -0.05 else "inline with history")
            print(f"  Historical vs expected: history{_fmt_pct(rev_yoy)} vs fwd{_fmt_pct(fwd_rev)} -> {label}")
        print()

    # Insider signals (US only)
    insider = s.get("insider_signal")
    insider_net = s.get("insider_net_3m_m")
    if insider is not None:
        print("Insider Activity (management buy/sell)")
        if insider == "buying":
            print(f"  Last 3m net buy: {currency}{insider_net:.1f}M -> positive signal")
        elif insider == "selling":
            print(f"  Last 3m net sell: {currency}{abs(insider_net):.1f}M -> caution signal")
        else:
            print("  Last 3m: neutral")
        print()


def print_report(scored_stocks: list[dict], summary_only: bool = False):
    sorted_stocks = sorted(scored_stocks, key=lambda x: x.get("score", 0), reverse=True)
    print_summary_table(sorted_stocks)
    if not summary_only:
        for s in sorted_stocks:
            print_detail(s)
