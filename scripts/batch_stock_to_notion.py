#!/usr/bin/env python3
"""Batch query stock data and append a summary table to a Notion page.

Usage:
  python batch_stock_to_notion.py
  python batch_stock_to_notion.py NVDA AMD MSFT
  python batch_stock_to_notion.py 600519 300308 0700.HK
"""
import argparse
import io
import json
import math
import sys
from datetime import datetime

sys.path.insert(0, 'D:/project')

import requests
import yfinance as yf

from stocks_config import NOTION_TOKEN

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

DEFAULT_PAGE_ID = "35a608063a3b805c82c8e212fd1eb6a3"
DEFAULT_TICKERS = [
    "NVDA", "AMD", "INTC", "QCOM",
    "MSFT", "AMZN", "GOOGL", "META",
    "MU", "WDC", "STX",
    "AMAT", "LRCX", "KLAC",
    "COHR", "LITE",
    "ISRG", "TER",
    "AVGO", "MRVL", "TXN", "ADI",
]

HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Content-Type": "application/json",
    "Notion-Version": "2022-06-28",
}


def clean_page_id(raw: str) -> str:
    text = raw.strip()
    if "notion.so/" in text:
        text = text.split("notion.so/", 1)[1].split("?", 1)[0].split("#", 1)[0]
        text = text.rsplit("-", 1)[-1]
    return text.replace("-", "")


def normalize_ticker(ticker: str) -> str:
    tk = ticker.strip().upper()
    if tk.endswith(".US"):
        return tk[:-3]
    if tk.endswith(".SH"):
        return tk[:-3] + ".SS"
    if tk.isdigit() and len(tk) == 6:
        return tk + (".SS" if tk.startswith("6") else ".SZ")
    return tk


def safe_float(value):
    if value is None:
        return None
    try:
        f = float(value)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except Exception:
        return None


def pct(value):
    if value is None:
        return "N/A"
    arrow = "+" if value >= 0 else ""
    return f"{arrow}{value:.1f}%"


def money(value, prefix="$"):
    if value is None:
        return "N/A"
    return f"{prefix}{value:.2f}"


def ratio(value, suffix="x"):
    if value is None:
        return "N/A"
    return f"{value:.1f}{suffix}"


def cell(text, bold=False):
    node = {"type": "text", "text": {"content": str(text)}}
    if bold:
        node["annotations"] = {"bold": True}
    return [node]


def tr(cells):
    return {"object": "block", "type": "table_row", "table_row": {"cells": cells}}


def rich(text, bold=False):
    node = {"type": "text", "text": {"content": str(text)}}
    if bold:
        node["annotations"] = {"bold": True}
    return node


def h2(text):
    return {"object": "block", "type": "heading_2", "heading_2": {"rich_text": [rich(text)]}}


def para(text):
    return {"object": "block", "type": "paragraph", "paragraph": {"rich_text": [rich(text)]}}


def div():
    return {"object": "block", "type": "divider", "divider": {}}


def table(headers, rows):
    children = [tr([cell(h, bold=True) for h in headers])]
    children.extend(tr([cell(v) for v in row]) for row in rows)
    return {
        "object": "block",
        "type": "table",
        "table": {
            "table_width": len(headers),
            "has_column_header": True,
            "has_row_header": False,
            "children": children,
        },
    }


def append_blocks(page_id, blocks):
    url = f"https://api.notion.com/v1/blocks/{page_id}/children"
    for i in range(0, len(blocks), 100):
        body = json.dumps({"children": blocks[i:i + 100]}, ensure_ascii=False)
        r = requests.patch(url, headers=HEADERS, data=body.encode("utf-8"), timeout=30)
        if not r.ok:
            raise RuntimeError(f"Notion append failed {r.status_code}: {r.text[:500]}")


def fetch_stock(ticker: str):
    yf_ticker = normalize_ticker(ticker)
    row = {"input": ticker, "ticker": yf_ticker}
    try:
        stock = yf.Ticker(yf_ticker)
        info = stock.info or {}
        hist_1y = stock.history(period="1y", auto_adjust=False)
        hist_3y = stock.history(period="3y", auto_adjust=False)

        price = safe_float(info.get("currentPrice") or info.get("regularMarketPrice"))
        if price is None and not hist_1y.empty:
            price = safe_float(hist_1y["Close"].iloc[-1])

        w52_low = safe_float(info.get("fiftyTwoWeekLow"))
        w52_high = safe_float(info.get("fiftyTwoWeekHigh"))
        if not hist_1y.empty:
            w52_low = w52_low or safe_float(hist_1y["Close"].min())
            w52_high = w52_high or safe_float(hist_1y["Close"].max())

        low_3y = safe_float(hist_3y["Close"].min()) if not hist_3y.empty else None
        from_high = (price / w52_high - 1) * 100 if price and w52_high else None
        gain_1y = (price / safe_float(hist_1y["Close"].iloc[0]) - 1) * 100 if price and not hist_1y.empty else None
        gain_3y_low = (price / low_3y - 1) * 100 if price and low_3y else None

        revenue_growth = safe_float(info.get("revenueGrowth"))
        revenue_growth_pct = revenue_growth * 100 if revenue_growth is not None else None
        earnings_growth = safe_float(info.get("earningsGrowth"))
        earnings_growth_pct = earnings_growth * 100 if earnings_growth is not None else None
        gross_margin = safe_float(info.get("grossMargins"))
        gross_margin_pct = gross_margin * 100 if gross_margin is not None else None
        forward_pe = safe_float(info.get("forwardPE"))
        peg = forward_pe / revenue_growth_pct if forward_pe and revenue_growth_pct and revenue_growth_pct > 0 else None

        notes = []
        if from_high is not None and from_high >= -5:
            notes.append("near 52W high")
        if peg is not None:
            if peg < 0.8:
                notes.append("PEG low")
            elif peg > 2.5:
                notes.append("PEG high")
        if gross_margin_pct is not None and gross_margin_pct >= 50:
            notes.append("high GM")
        if revenue_growth_pct is not None and revenue_growth_pct >= 30:
            notes.append("high growth")

        row.update({
            "name": info.get("shortName") or info.get("longName") or yf_ticker,
            "price": price,
            "w52_low": w52_low,
            "w52_high": w52_high,
            "from_high": from_high,
            "gain_1y": gain_1y,
            "gain_3y_low": gain_3y_low,
            "market_cap_b": safe_float(info.get("marketCap")) / 1e9 if safe_float(info.get("marketCap")) else None,
            "trailing_pe": safe_float(info.get("trailingPE")),
            "forward_pe": forward_pe,
            "peg": peg,
            "gross_margin": gross_margin_pct,
            "revenue_growth": revenue_growth_pct,
            "earnings_growth": earnings_growth_pct,
            "notes": ", ".join(notes),
            "error": "",
        })
    except Exception as exc:
        row.update({"name": "", "error": str(exc)})
    return row


def build_rows(data):
    rows = []
    for r in data:
        if r.get("error"):
            rows.append([r["input"], r["ticker"], "ERROR", r["error"], "", "", "", "", "", "", "", "", "", ""])
            continue
        rows.append([
            r["input"],
            r["name"][:36],
            money(r.get("price")),
            money(r.get("w52_low")),
            money(r.get("w52_high")),
            pct(r.get("from_high")),
            pct(r.get("gain_1y")),
            pct(r.get("gain_3y_low")),
            ratio(r.get("market_cap_b"), "B"),
            ratio(r.get("forward_pe")),
            f"{r['peg']:.2f}" if r.get("peg") is not None else "N/A",
            pct(r.get("gross_margin")),
            pct(r.get("revenue_growth")),
            r.get("notes") or "",
        ])
    return rows


def main():
    parser = argparse.ArgumentParser(description="Batch query stock data and append it to a Notion page.")
    parser.add_argument("tickers", nargs="*", help="Tickers, e.g. NVDA AMD 600519 0700.HK")
    parser.add_argument("--page", default=DEFAULT_PAGE_ID, help="Notion page URL or page ID")
    args = parser.parse_args()

    page_id = clean_page_id(args.page)
    tickers = args.tickers or DEFAULT_TICKERS

    print(f"Querying {len(tickers)} tickers...")
    data = []
    for i, tk in enumerate(tickers, 1):
        print(f"[{i}/{len(tickers)}] {tk}", flush=True)
        data.append(fetch_stock(tk))

    headers = [
        "Ticker", "Name", "Price", "52W Low", "52W High", "From High",
        "1Y", "3Y From Low", "MktCap", "Fwd PE", "PEG", "Gross Margin",
        "Rev Growth", "Notes",
    ]
    title = "Batch Stock Data  " + datetime.now().strftime("%Y-%m-%d %H:%M")
    blocks = [
        div(),
        h2(title),
        para("Data source: yfinance. Price, valuation, growth, and 52-week position are live query results."),
        table(headers, build_rows(data)),
    ]

    append_blocks(page_id, blocks)
    print("[OK] Data appended to Notion")
    print("Page: https://www.notion.so/" + page_id)


if __name__ == "__main__":
    main()
