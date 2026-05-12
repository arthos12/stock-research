#!/usr/bin/env python3
"""
Growth Scanner — 美股 + 港股业绩增长扫描
找出指定赛道/板块中营收和利润增速最快的公司，按增速排名。

用法:
  python scripts/growth_scanner.py                        # 扫描全部默认赛道
  python scripts/growth_scanner.py --sector AI芯片          # 指定赛道
  python scripts/growth_scanner.py --market US             # 仅美股
  python scripts/growth_scanner.py --market HK             # 仅港股
  python scripts/growth_scanner.py --tickers NVDA,AMD,MU   # 自定义股票池
  python scripts/growth_scanner.py --top 15                # 显示前15名
  python scripts/growth_scanner.py --sort peg              # 按PEG排序
  python scripts/growth_scanner.py --list-sectors          # 列出所有赛道
  python scripts/growth_scanner.py --export results.json   # 导出JSON
"""

import argparse
import io
import json
import sys
import time
from datetime import datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

# ══════════════════════════════════════════════════════════
# 赛道定义（可自行增删）
# ══════════════════════════════════════════════════════════
SECTORS = {
    "AI芯片": {
        "tickers": ["NVDA", "AMD", "AVGO", "MRVL", "INTC", "QCOM", "TXN", "ADI"],
        "desc": "AI算力芯片 / GPU / 数据中心芯片 / 模拟芯片",
    },
    "云计算": {
        "tickers": ["MSFT", "AMZN", "GOOGL", "META", "CRM", "ORCL", "NOW", "SNOW", "NET"],
        "desc": "云计算平台 / AI服务化 / SaaS",
    },
    "存储": {
        "tickers": ["MU", "WDC", "STX", "PSTG", "NTAP"],
        "desc": "HBM / DRAM / NAND / 企业存储",
    },
    "半导体设备": {
        "tickers": ["AMAT", "LRCX", "KLAC", "ASML", "TER", "ENTG", "AMKR"],
        "desc": "芯片制造设备 / 测试 / 封装",
    },
    "CPO光模块": {
        "tickers": ["COHR", "LITE", "FN", "AAOI", "CIEN", "INFN"],
        "desc": "数据中心光互联 / 800G光模块",
    },
    "机器人": {
        "tickers": ["ISRG", "TER", "ROK", "ZBRA", "PATH"],
        "desc": "手术机器人 / 工业自动化",
    },
    "芯片设计": {
        "tickers": ["SNPS", "CDNS", "ARM"],
        "desc": "EDA / IP / 芯片设计工具",
    },
    "网络安全": {
        "tickers": ["CRWD", "PANW", "ZS", "FTNT", "OKTA", "S"],
        "desc": "AI驱动网络安全 / 零信任",
    },
    "金融科技": {
        "tickers": ["SQ", "COIN", "AFRM", "SOFI", "HOOD"],
        "desc": "数字支付 / 加密 / 金融科技",
    },
    "电动车": {
        "tickers": ["TSLA", "RIVN", "LCID", "XPEV", "NIO"],
        "desc": "电动车 / 智能驾驶",
    },
    "香港科技": {
        "tickers": [
            "0700.HK", "9988.HK", "9618.HK", "9888.HK", "3690.HK",
            "1810.HK", "2015.HK", "1024.HK", "1833.HK", "6610.HK",
        ],
        "desc": "港股科技龙头 / 互联网 / 消费电子",
    },
    "香港消费": {
        "tickers": ["0960.HK", "2331.HK", "2020.HK", "0268.HK", "1876.HK", "9992.HK"],
        "desc": "港股消费品牌 / 运动 / 餐饮",
    },
}

DELAY = 0.6  # yfinance 请求间隔（秒）


def fetch_stock(ticker: str) -> dict | None:
    """拉取单只股票的关键数据"""
    import yfinance as yf

    try:
        t = yf.Ticker(ticker)
        info = t.info
        if not info or "symbol" not in info:
            return None

        # ── 价格 & 估值 ──
        price = info.get("currentPrice") or info.get("regularMarketPrice") or info.get("previousClose")
        mkt_cap = info.get("marketCap")
        fwd_pe = info.get("forwardPE")
        peg = info.get("pegRatio")
        trailing_pe = info.get("trailingPE")
        pb = info.get("priceToBook")
        gross_margin = info.get("grossMargins")
        if gross_margin:
            gross_margin *= 100

        # ── 52周高低 ──
        hi52 = info.get("fiftyTwoWeekHigh")
        lo52 = info.get("fiftyTwoWeekLow")
        from_high = ((price - hi52) / hi52 * 100) if price and hi52 else None

        # ── 营收和利润增速（从年报计算）──
        rev_growth, earn_growth, rev_3y_cagr, report_year = _calc_growth(t)

        # ── 分析师预期增速 ──
        fwd_rev_growth = info.get("revenueGrowth")
        if fwd_rev_growth:
            fwd_rev_growth *= 100
        fwd_earn_growth = info.get("earningsGrowth")
        if fwd_earn_growth:
            fwd_earn_growth *= 100

        name = info.get("longName") or info.get("shortName") or ticker
        sector = info.get("sector", "")
        industry = info.get("industry", "")

        # 数据质量标记
        dq_flags = []
        if peg is None:
            dq_flags.append("无PEG")
        if fwd_pe is None:
            dq_flags.append("无FwdPE")
        if rev_growth is not None and fwd_rev_growth is not None:
            diff = abs(rev_growth - fwd_rev_growth)
            if diff > 30:
                dq_flags.append(f"增速口径差异({diff:.0f}%)")
        if rev_growth is not None and abs(rev_growth) > 200:
            dq_flags.append(f"增速偏高({rev_growth:.0f}%)")

        return {
            "ticker": ticker,
            "name": name,
            "price": price,
            "mkt_cap": mkt_cap,
            "fwd_pe": fwd_pe,
            "trailing_pe": trailing_pe,
            "peg": peg,
            "pb": pb,
            "gross_margin": gross_margin,
            "hi52": hi52,
            "lo52": lo52,
            "from_high_pct": from_high,
            "rev_growth": rev_growth,
            "earn_growth": earn_growth,
            "rev_3y_cagr": rev_3y_cagr,
            "fwd_rev_growth": fwd_rev_growth,
            "fwd_earn_growth": fwd_earn_growth,
            "sector": sector,
            "industry": industry,
            "dq_flags": dq_flags,
            "report_period": report_year,
        }
    except Exception as e:
        print(f"  ⚠ {ticker} 拉取失败: {e}")
        return None


def _calc_growth(t) -> tuple[float | None, float | None, float | None, str | None]:
    """从年报计算营收增速和利润增速，返回 (rev_growth, earn_growth, rev_3y_cagr, report_year)"""
    try:
        financials = t.financials
        if financials is None or financials.empty:
            return None, None, None, None

        # 按列（年份）排序，取最近两年
        cols = sorted(financials.columns, reverse=True)
        if len(cols) < 2:
            return None, None, None, None

        report_year = str(cols[0])[:4] if hasattr(cols[0], '__str__') else None

        # 营收增速（最近年报 vs 前一年）
        rev_row = financials.loc["Total Revenue"] if "Total Revenue" in financials.index else None
        rev_growth = None
        rev_3y = None
        if rev_row is not None and len(cols) >= 2:
            r0 = rev_row.get(cols[0])
            r1 = rev_row.get(cols[1])
            if r0 and r1 and r1 != 0:
                rev_growth = (r0 / r1 - 1) * 100
            if len(cols) >= 4:
                r3 = rev_row.get(cols[3])
                if r0 and r3 and r3 != 0:
                    rev_3y = ((r0 / r3) ** (1 / 3) - 1) * 100

        # 利润增速
        ni_row = financials.loc["Net Income"] if "Net Income" in financials.index else None
        earn_growth = None
        if ni_row is not None and len(cols) >= 2:
            n0 = ni_row.get(cols[0])
            n1 = ni_row.get(cols[1])
            if n0 and n1 and n1 != 0:
                earn_growth = (n0 / n1 - 1) * 100

        return rev_growth, earn_growth, rev_3y, report_year
    except Exception:
        return None, None, None, None


def fmt_val(v, fmt_spec, suffix=""):
    """安全格式化数值"""
    import math
    if v is None:
        return "—"
    try:
        fv = float(v)
        if math.isnan(fv) or math.isinf(fv):
            return "—"
        return format(fv, fmt_spec) + suffix
    except (ValueError, TypeError):
        return str(v)


def fmt_mkt_cap(v):
    """市值格式化"""
    if v is None:
        return "—"
    if v >= 1e12:
        return f"{v/1e12:.1f}T"
    if v >= 1e9:
        return f"{v/1e9:.0f}B"
    if v >= 1e6:
        return f"{v/1e6:.0f}M"
    return f"{v:.0f}"


def print_table(results: list[dict], sort_by: str, top_n: int):
    """打印排名表格"""
    if not results:
        print("无数据。")
        return

    # 排序
    key_map = {
        "rev_growth": "rev_growth",
        "earn_growth": "earn_growth",
        "peg": "peg",
        "fwd_pe": "fwd_pe",
        "market_cap": "mkt_cap",
        "gross_margin": "gross_margin",
        "rev_3y_cagr": "rev_3y_cagr",
    }
    sort_key = key_map.get(sort_by, "rev_growth")
    # PEG 和 PE 升序（越小越好），其他降序
    reverse = sort_key not in ("peg", "fwd_pe")
    sorted_results = sorted(
        results,
        key=lambda x: x.get(sort_key) if x.get(sort_key) is not None else (9999 if not reverse else -9999),
        reverse=reverse,
    )
    sorted_results = sorted_results[:top_n]

    label = {
        "rev_growth": "营收增速(YoY)",
        "earn_growth": "利润增速(YoY)",
        "rev_3y_cagr": "营收3年CAGR",
        "peg": "PEG",
        "fwd_pe": "Fwd PE",
        "market_cap": "市值",
        "gross_margin": "毛利率",
    }[sort_by]

    periods = set(r.get("report_period", "") for r in sorted_results if r.get("report_period"))
    period_info = f"年报={','.join(sorted(periods))}" if periods else ""

    print(f"\n{'═' * 100}")
    print(f"  Top {min(top_n, len(sorted_results))} 按 {label} 排名  ({datetime.now().strftime('%Y-%m-%d %H:%M')})  {period_info}")
    print(f"{'═' * 100}")

    header = (
        f"{'排名':<4} {'代码':<10} {'名称':<18} {'行业':<16} {'价格':>8} {'市值':>7} "
        f"{'营收YoY':>8} {'利润YoY':>8} {'Fwd PE':>7} {'PEG':>6} "
        f"{'毛利率':>6} {'距高点':>7}"
    )
    print(header)
    print("─" * 110)

    for i, row in enumerate(sorted_results, 1):
        industry = row.get("industry", "") or row.get("sector", "")
        flags = row.get("dq_flags", [])
        flag_str = (" ⚠️" + ",".join(flags)) if flags else ""
        line = (
            f"{i:<4} "
            f"{row['ticker']:<10} "
            f"{row['name'][:18]:<18} "
            f"{industry[:14]:<14} "
            f"{fmt_val(row['price'], '.1f'):>8} "
            f"{fmt_mkt_cap(row['mkt_cap']):>7} "
            f"{fmt_val(row['rev_growth'], '.1f', '%'):>8} "
            f"{fmt_val(row['earn_growth'], '.1f', '%'):>8} "
            f"{fmt_val(row['fwd_pe'], '.1f'):>7} "
            f"{fmt_val(row['peg'], '.2f'):>6} "
            f"{fmt_val(row['gross_margin'], '.1f', '%'):>6} "
            f"{fmt_val(row['from_high_pct'], '.1f', '%'):>7}"
            f"{flag_str}"
        )
        print(line)

    print("─" * 110)
    print(f"  {len(sorted_results)} 只股票  |  — 表示数据缺失")

    # 数据质量提醒
    flagged = [r for r in sorted_results if r.get("dq_flags")]
    if flagged:
        print("\n  ⚠️ 数据质量提醒：")
        for r in flagged:
            print(f"  {r['ticker']} {r.get('name','')[:15]}: {', '.join(r['dq_flags'])}")


def list_sectors():
    """列出所有预定义赛道"""
    print("\n预定义赛道：")
    for name, info in SECTORS.items():
        print(f"  {name:<10}  ({len(info['tickers'])} 只)  {info['desc']}")


def collect_tickers(sector_filter: str | None, market_filter: str | None, custom_tickers: str | None) -> list[str]:
    """根据筛选条件收集股票池"""
    if custom_tickers:
        return [t.strip() for t in custom_tickers.split(",") if t.strip()]

    tickers = []
    for name, info in SECTORS.items():
        if sector_filter and sector_filter not in name:
            continue
        for t in info["tickers"]:
            if market_filter == "US" and ".HK" in t:
                continue
            if market_filter == "HK" and ".HK" not in t:
                continue
            tickers.append(t)
    return tickers


def describe_stock(ticker: str):
    """查看单只股票的详细档案"""
    import yfinance as yf
    t = yf.Ticker(ticker)
    info = t.info
    if not info or "symbol" not in info:
        print(f"未找到 {ticker}")
        return

    print(f"\n{'═' * 60}")
    print(f"  {info.get('longName', ticker)} ({ticker})")
    print(f"{'═' * 60}")
    print(f"  Sector:     {info.get('sector', '—')}")
    print(f"  Industry:   {info.get('industry', '—')}")
    print(f"  Country:    {info.get('country', '—')}")
    print(f"  Employees:  {info.get('fullTimeEmployees', '—')}")
    print(f"  Website:    {info.get('website', '—')}")
    print(f"  Summary:    {(info.get('longBusinessSummary') or '')[:300]}...")
    print(f"{'─' * 60}")
    print(f"  Price:      {info.get('currentPrice', '—')}")
    print(f"  Mkt Cap:    {fmt_mkt_cap(info.get('marketCap'))}")
    print(f"  52W Range:  {info.get('fiftyTwoWeekLow', '—')} — {info.get('fiftyTwoWeekHigh', '—')}")
    print(f"  Fwd PE:     {fmt_val(info.get('forwardPE'), '.1f')}")
    print(f"  PEG:        {fmt_val(info.get('pegRatio'), '.2f')}")
    print(f"  Trailing PE:{fmt_val(info.get('trailingPE'), '.1f')}")
    print(f"  PB:         {fmt_val(info.get('priceToBook'), '.2f')}")
    print(f"  Rev Growth: {fmt_val((info.get('revenueGrowth') or 0) * 100, '.1f', '%')}")
    print(f"  Earn Growth:{fmt_val((info.get('earningsGrowth') or 0) * 100, '.1f', '%')}")
    print(f"  Gross Margin:{fmt_val((info.get('grossMargins') or 0) * 100, '.1f', '%')}")
    print(f"  ROE:        {fmt_val((info.get('returnOnEquity') or 0) * 100, '.1f', '%')}")
    print(f"  Div Yield:  {fmt_val((info.get('dividendYield') or 0) * 100, '.2f', '%')}")
    print(f"{'═' * 60}")


def main():
    parser = argparse.ArgumentParser(description="Growth Scanner — 美股+港股业绩增长扫描")
    parser.add_argument("--sector", type=str, default=None, help="赛道名称（如 'AI芯片'）")
    parser.add_argument("--market", type=str, choices=["US", "HK", "ALL"], default="ALL", help="市场筛选")
    parser.add_argument("--tickers", type=str, default=None, help="自定义股票池，逗号分隔（如 NVDA,AMD,0700.HK）")
    parser.add_argument("--top", type=int, default=20, help="显示前N名 (default: 20)")
    parser.add_argument("--sort", type=str,
                        choices=["rev_growth", "earn_growth", "rev_3y_cagr", "peg", "fwd_pe", "market_cap", "gross_margin"],
                        default="rev_growth", help="排序指标 (default: rev_growth)")
    parser.add_argument("--list-sectors", action="store_true", help="列出所有预定义赛道")
    parser.add_argument("--describe", type=str, default=None, help="查看单只股票的详细档案（如 --describe NVDA）")
    parser.add_argument("--industry", type=str, default=None, help="按 yfinance 实际行业筛选（如 'Semiconductors'）")
    parser.add_argument("--export", type=str, default=None, help="导出 JSON 文件路径")
    args = parser.parse_args()

    if args.list_sectors:
        list_sectors()
        return

    if args.describe:
        describe_stock(args.describe)
        return

    tickers = collect_tickers(args.sector, args.market, args.tickers)
    if not tickers:
        print("没有匹配的股票。用 --list-sectors 查看可用赛道。")
        return

    sector_info = f"赛道={args.sector}" if args.sector else f"市场={args.market}"
    print(f"\n扫描 {len(tickers)} 只股票 ({sector_info})，每只间隔 {DELAY}s ...\n")

    results = []
    for i, tk in enumerate(tickers, 1):
        print(f"  [{i}/{len(tickers)}] {tk} ...", end=" ", flush=True)
        data = fetch_stock(tk)
        if data:
            # 行业筛选（如果指定）
            if args.industry:
                ind = (data.get("industry") or "").lower()
                sec = (data.get("sector") or "").lower()
                if args.industry.lower() not in ind and args.industry.lower() not in sec:
                    print(f"✗ 行业={data.get('industry')}（不匹配）")
                    time.sleep(DELAY)
                    continue
            results.append(data)
            g = data.get("rev_growth")
            g_str = f"+{g:.0f}%" if g and g > 0 else (f"{g:.0f}%" if g else "—")
            ind = data.get("industry", "")
            print(f"✓ {ind} 营收YoY={g_str}")
        else:
            print("✗")
        time.sleep(DELAY)

    if args.export:
        with open(args.export, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        print(f"\n结果已导出 → {args.export}")

    print_table(results, args.sort, args.top)


if __name__ == "__main__":
    main()
