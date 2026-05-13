#!/usr/bin/env python3
"""
统一股票分析入口
用法:
  python scripts/analyze.py NVDA,AMD,300308,MSFT
  python scripts/analyze.py --preset 半导体设备
  python scripts/analyze.py --watchlist
  python scripts/analyze.py --preset 云平台 --watchlist 高成长新兴
  python scripts/analyze.py NVDA --summary-only
  python scripts/analyze.py NVDA --export results.json
"""
import argparse
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.path.insert(0, "D:/project")
sys.path.insert(0, "D:/project/scripts")

from stocks_config import SCORE_WEIGHTS, PRESETS, SECTOR_MAP
from _score import score_stock
from _display import print_report

FETCH_US = Path("D:/project/scripts/_fetch_us.py")
FETCH_A  = Path("D:/project/scripts/_fetch_a.py")
WATCHLIST_PATH = Path("D:/project/data/watchlist.json")


def detect_market(ticker: str) -> str:
    t = ticker.strip()
    if t.endswith(".HK"):
        return "HK"
    if t.isdigit() and len(t) == 6:
        return "A"
    return "US"


def split_by_market(tickers: list[str]) -> tuple[list[str], list[str]]:
    us, a = [], []
    for t in tickers:
        if detect_market(t) == "A":
            a.append(t)
        else:
            us.append(t)
    return us, a


def run_fetcher(script: Path, tickers: list[str]) -> list[dict]:
    if not tickers:
        return []
    print(f"\n  Fetching: {', '.join(tickers)}", flush=True)
    result = subprocess.run(
        [sys.executable, str(script), ",".join(tickers)],
        stdout=subprocess.PIPE,
        stderr=None,
        text=True,
        encoding="utf-8",
        timeout=300,
    )
    if result.returncode != 0:
        print(f"! {script.name} returned error code {result.returncode}", file=sys.stderr)
        return []
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as e:
        print(f"! {script.name} output parse failed: {e}", file=sys.stderr)
        return []


def load_watchlist(group: str = None) -> list[str]:
    if not WATCHLIST_PATH.exists():
        print(f"! watchlist file not found: {WATCHLIST_PATH}", file=sys.stderr)
        return []
    with open(WATCHLIST_PATH, encoding="utf-8") as f:
        wl = json.load(f)
    tickers = []
    if group:
        if group not in wl:
            print(f"! watchlist has no group '{group}', available: {list(wl.keys())}", file=sys.stderr)
        else:
            tickers = wl[group].get("tickers", [])
    else:
        for g in wl.values():
            tickers.extend(g.get("tickers", []))
    return tickers


def collect_tickers(args) -> list[str]:
    tickers = []

    if args.tickers:
        for t in args.tickers.split(","):
            t = t.strip()
            if t:
                tickers.append(t)

    if args.preset:
        if args.preset not in PRESETS:
            print(f"! unknown preset: {args.preset}, available: {list(PRESETS.keys())}", file=sys.stderr)
        else:
            tickers.extend(PRESETS[args.preset])

    if args.watchlist is not None:
        wl_group = args.watchlist if args.watchlist != "" else None
        tickers.extend(load_watchlist(wl_group))

    seen = set()
    deduped = []
    for t in tickers:
        if t not in seen:
            seen.add(t)
            deduped.append(t)
    return deduped


def main():
    parser = argparse.ArgumentParser(description="Stock Analyzer — US + A-share unified entry")
    parser.add_argument("tickers", nargs="?", default="",
                        help="Comma-separated tickers, e.g. NVDA,AMD,300308")
    parser.add_argument("--preset", default="",
                        help=f"Preset pool name, available: {list(PRESETS.keys())}")
    parser.add_argument("--watchlist", nargs="?", const="", default=None,
                        help="Load watchlist, optionally specify group, e.g. --watchlist 高成长新兴")
    parser.add_argument("--summary-only", action="store_true",
                        help="Show summary table only, no individual details")
    parser.add_argument("--export", default="",
                        help="Export JSON to file, e.g. --export data/results.json")
    parser.add_argument("--list-presets", action="store_true",
                        help="List all available preset pools")
    args = parser.parse_args()

    if args.list_presets:
        for name, tickers in PRESETS.items():
            print(f"  {name}: {', '.join(tickers)}")
        return

    tickers = collect_tickers(args)
    if not tickers:
        parser.print_help()
        sys.exit(1)

    us_tickers, a_tickers = split_by_market(tickers)

    us_data = run_fetcher(FETCH_US, us_tickers)
    a_data  = run_fetcher(FETCH_A,  a_tickers)

    all_data = us_data + a_data

    if not all_data:
        print("X All stock fetches failed", file=sys.stderr)
        sys.exit(1)

    for s in all_data:
        s["sector"] = SECTOR_MAP.get(s["ticker"], "")
        if s.get("fetch_error"):
            s.update({"score": 0.0, "grade": "fetch-fail", "warnings": [s["fetch_error"]], "peg_upside_pct": None})
        else:
            result = score_stock(s)
            s.update(result)

    print_report(all_data, summary_only=args.summary_only)

    failed = [s for s in all_data if s.get("fetch_error")]
    if failed:
        print(f"\n! {len(failed)} stocks failed to fetch:")
        for s in failed:
            print(f"  {s['ticker']}: {s['fetch_error']}")

    if args.export:
        export_path = Path(args.export)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        with open(export_path, "w", encoding="utf-8") as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)
        print(f"\n> exported to {export_path}")


if __name__ == "__main__":
    main()
