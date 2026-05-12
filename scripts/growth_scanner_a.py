#!/usr/bin/env python3
"""
A股业绩增长扫描器（新浪后端 — TUN 模式下稳定可用）

数据源：
  新浪财经 → 利润表 + 资产负债表（年度数据，自己算增速）
  新浪行情 → 最新收盘价
  新浪行业分类 → 申万行业

用法:
  python scripts/growth_scanner_a.py                          # 扫描全部预定义主题
  python scripts/growth_scanner_a.py --theme AI算力             # 预定义主题赛道
  python scripts/growth_scanner_a.py --tickers 300308,300394   # 自定义股票池
  python scripts/growth_scanner_a.py --industry 光模块          # 按申万行业筛选（模糊匹配）
  python scripts/growth_scanner_a.py --top 15 --sort roe       # 按ROE排名
  python scripts/growth_scanner_a.py --list-themes             # 列出预定义主题
  python scripts/growth_scanner_a.py --export results.json     # 导出JSON
"""

import argparse
import io
import json
import math
import os
import sys
import time
from datetime import datetime, timedelta

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
os.environ["NO_PROXY"] = "*"

import akshare as ak
import pandas as pd

# ══════════════════════════════════════════════════════════
# A股预定义主题赛道
# ══════════════════════════════════════════════════════════
A_THEMES = {
    "AI算力": {
        "tickers": ["300308", "300394", "300502", "300570", "002281", "688313", "301205", "300548"],
        "names": ["中际旭创", "天孚通信", "新易盛", "太辰光", "光迅科技", "仕佳光子", "联特科技", "博创科技"],
        "desc": "光模块/光器件/光电芯片",
    },
    "PCB制造": {
        "tickers": ["300476", "002916", "002384", "603228", "002463", "300814"],
        "names": ["胜宏科技", "深南电路", "东山精密", "景旺电子", "沪电股份", "中富电路"],
        "desc": "高多层板/HDI/封装基板",
    },
    "机器人": {
        "tickers": ["300757", "688017", "002747", "300024", "688165", "603283", "300124"],
        "names": ["罗博特科", "绿的谐波", "埃斯顿", "机器人", "埃夫特", "赛腾股份", "汇川技术"],
        "desc": "工业机器人/减速器/伺服",
    },
    "半导体": {
        "tickers": ["002371", "688012", "002049", "603501", "688396", "688536", "300661", "688981"],
        "names": ["北方华创", "中微公司", "紫光国微", "韦尔股份", "华润微", "思瑞浦", "圣邦股份", "中芯国际"],
        "desc": "芯片制造/设备/设计",
    },
    "新能源": {
        "tickers": ["300750", "002594", "601012", "688599", "300274", "600438"],
        "names": ["宁德时代", "比亚迪", "隆基绿能", "天合光能", "阳光电源", "通威股份"],
        "desc": "锂电池/光伏/储能",
    },
    "消费电子": {
        "tickers": ["002475", "601138", "002241", "300433", "603160", "688036"],
        "names": ["立讯精密", "工业富联", "歌尔股份", "蓝思科技", "汇顶科技", "传音控股"],
        "desc": "精密制造/代工/零部件",
    },
    "医药生物": {
        "tickers": ["300760", "300122", "000661", "600276", "300347", "688185"],
        "names": ["迈瑞医疗", "智飞生物", "长春高新", "恒瑞医药", "泰格医药", "康希诺"],
        "desc": "医疗器械/创新药/CRO",
    },
}

DELAY = 0.8
YEARS_BACK = 4


# ══════════════════════════════════════════════════════════
# 数据获取（仅用新浪接口）
# ══════════════════════════════════════════════════════════

def _sina_prefix(code: str) -> str:
    return f"sh{code}" if code.startswith(("6", "9")) else f"sz{code}"


def _find_col(columns: list[str], keywords: list[str]) -> str | None:
    """容错列名匹配：按关键词顺序找第一个存在的列"""
    for kw in keywords:
        # 精确匹配
        if kw in columns:
            return kw
        # 模糊匹配（包含任一关键词）
        for c in columns:
            if kw in c:
                return c
    return None


def get_financial_growth(code: str) -> dict:
    """从新浪财报计算营收/利润增速、ROE、毛利率（含数据质量标记）"""
    prefix = _sina_prefix(code)
    result = {
        "rev_growth": None, "profit_growth": None, "rev_3y_cagr": None,
        "gross_margin": None, "net_margin": None, "roe": None,
        "revenue_latest": None, "profit_latest": None,
        "equity_latest": None, "shares": None,
        "report_period": None,  # 用于计算增速的报告期
        "dq_flags": [],  # 数据质量标记
    }
    try:
        income = ak.stock_financial_report_sina(stock=prefix, symbol="利润表")
        balance = ak.stock_financial_report_sina(stock=prefix, symbol="资产负债表")
    except Exception:
        result["dq_flags"].append("财报API失败")
        return result

    try:
        # —— 提取年报数据 ——
        def is_annual(row):
            d = str(row.iloc[0])
            return d.endswith("1231")

        inc_annual = income[income.apply(is_annual, axis=1)].copy()
        bal_annual = balance[balance.apply(is_annual, axis=1)].copy()

        if inc_annual.empty:
            result["dq_flags"].append("无年报数据")
            return result

        inc_annual = inc_annual.reset_index(drop=True)
        bal_annual = bal_annual.reset_index(drop=True)

        report_period = str(inc_annual.iloc[0].iloc[0])
        result["report_period"] = report_period[:4]  # 年份

        # —— 数据新鲜度检查 ——
        try:
            from datetime import datetime
            rp_year = int(report_period[:4])
            if datetime.now().year - rp_year > 1:
                result["dq_flags"].append(f"财报滞后({rp_year}年)")
        except Exception:
            pass

        # —— 营收增速（容错列名匹配）——
        rev_col = _find_col(income.columns, ["营业总收入", "营业收入"])
        if rev_col and rev_col in inc_annual.columns and len(inc_annual) >= 2:
            r0 = _num(inc_annual.iloc[0].get(rev_col))
            r1 = _num(inc_annual.iloc[1].get(rev_col))
            result["revenue_latest"] = r0
            if r0 and r1 and r1 > 0:
                g = (r0 / r1 - 1) * 100
                result["rev_growth"] = g
                if g > 500:
                    result["dq_flags"].append(f"营收增速异常({g:.0f}%)")
            elif r0 and r1 and r1 < 0:
                result["dq_flags"].append("营收基数年为负")
            # 3年CAGR
            if len(inc_annual) >= 4:
                r3 = _num(inc_annual.iloc[3].get(rev_col))
                if r0 and r3 and r3 > 0:
                    result["rev_3y_cagr"] = ((r0 / r3) ** (1 / 3) - 1) * 100

        # —— 利润增速（容错列名匹配）——
        profit_col = _find_col(income.columns,
                               ["归属于母公司所有者的净利润", "净利润", "归属于上市公司股东的净利润"])
        if profit_col and profit_col in inc_annual.columns and len(inc_annual) >= 2:
            n0 = _num(inc_annual.iloc[0].get(profit_col))
            n1 = _num(inc_annual.iloc[1].get(profit_col))
            result["profit_latest"] = n0
            if n0 and n1:
                if n1 > 0:
                    g = (n0 / n1 - 1) * 100
                    result["profit_growth"] = g
                    if g > 500:
                        result["dq_flags"].append(f"利润增速异常({g:.0f}%)")
                elif n0 > 0:
                    result["profit_growth"] = None  # 扭亏为盈，增速无意义
                    result["dq_flags"].append("扭亏(增速无意义)")
                elif n0 < 0 and n1 < 0:
                    result["dq_flags"].append("连续亏损")

        # —— 毛利率 ——
        cost_col = _find_col(income.columns, ["营业成本", "营业总成本"])
        if rev_col and rev_col in inc_annual.columns and cost_col and cost_col in inc_annual.columns:
            rev = _num(inc_annual.iloc[0].get(rev_col))
            cost = _num(inc_annual.iloc[0].get(cost_col))
            if rev and cost and rev > 0:
                gm = (rev - cost) / rev * 100
                result["gross_margin"] = gm
                if gm < 0:
                    result["dq_flags"].append("毛利率为负")
                elif gm < 15:
                    result["dq_flags"].append("毛利率偏低(<15%)")

        # —— 净利率 ——
        rev0 = _num(inc_annual.iloc[0].get(rev_col)) if rev_col else None
        if rev0 and result.get("profit_latest") and rev0 > 0:
            result["net_margin"] = result["profit_latest"] / rev0 * 100

        # —— ROE ——
        equity_col = _find_col(balance.columns, ["归属于母公司股东权益合计", "所有者权益合计"])
        if not bal_annual.empty and equity_col and equity_col in bal_annual.columns:
            eq0 = _num(bal_annual.iloc[0].get(equity_col))
            if eq0 and result.get("profit_latest"):
                result["roe"] = result["profit_latest"] / eq0 * 100
                result["equity_latest"] = eq0

        # —— 总股本 ——
        share_cols = [c for c in balance.columns if "股本" in c or "实收资本" in c]
        if not bal_annual.empty and share_cols:
            sh = _num(bal_annual.iloc[0].get(share_cols[0]))
            if sh:
                result["shares"] = sh

    except Exception:
        result["dq_flags"].append("财报解析异常")

    return result


def get_price_and_pe(code: str) -> dict:
    """从新浪日线获取最新价格和52周高低"""
    prefix = _sina_prefix(code)
    result = {"price": None, "pe": None, "pb": None, "mkt_cap": None, "name": code}
    try:
        end = datetime.now().strftime("%Y%m%d")
        start = (datetime.now() - timedelta(days=10)).strftime("%Y%m%d")

        # 新浪日线（TUN 下稳定可用）
        hist = ak.stock_zh_a_daily(symbol=f"{prefix}{code}", start_date=start, end_date=end)
        if hist is None or hist.empty:
            return result

        # 列名是英文：date/open/high/low/close/volume
        close_col = "close" if "close" in hist.columns else "收盘"
        high_col = "high" if "high" in hist.columns else "最高"
        low_col = "low" if "low" in hist.columns else "最低"

        latest = hist.iloc[-1]
        price = _num(latest.get(close_col))
        result["price"] = price

        # 52周高低（延迟一下避免新浪限流）
        time.sleep(0.3)
        start_1y = (datetime.now() - timedelta(days=380)).strftime("%Y%m%d")
        hist_1y = ak.stock_zh_a_daily(symbol=f"{prefix}{code}", start_date=start_1y, end_date=end)
        if hist_1y is not None and not hist_1y.empty:
            result["hi52"] = _num(hist_1y[high_col].max())
            result["lo52"] = _num(hist_1y[low_col].min())
            if price and result["hi52"]:
                result["from_high_pct"] = (price / result["hi52"] - 1) * 100

    except Exception:
        pass  # Sina 行情取失败，用 yfinance 兜底

    # —— yfinance 兜底（Sina 行情间歇性失败时的后备方案）——
    if result["price"] is None:
        try:
            import yfinance as yf
            yf_ticker = f"{code}.SZ" if code.startswith(("0", "3")) else f"{code}.SS"
            t = yf.Ticker(yf_ticker)
            info = t.info
            if info and "symbol" in info:
                result["price"] = info.get("currentPrice") or info.get("regularMarketPrice")
                result["hi52"] = info.get("fiftyTwoWeekHigh")
                result["lo52"] = info.get("fiftyTwoWeekLow")
                if result["price"] and result["hi52"]:
                    result["from_high_pct"] = (result["price"] / result["hi52"] - 1) * 100
        except Exception:
            pass

    return result


def _num(v):
    """安全转 float"""
    if v is None or v == "" or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    try:
        return float(v)
    except (ValueError, TypeError):
        return None


# ══════════════════════════════════════════════════════════
# 格式化输出
# ══════════════════════════════════════════════════════════

def fmt_val(v, fmt_spec, suffix=""):
    if v is None:
        return "—"
    try:
        fv = float(v)
        if math.isnan(fv) or math.isinf(fv):
            return "—"
        return format(fv, fmt_spec) + suffix
    except (ValueError, TypeError):
        return str(v)


def fmt_cap(v):
    if v is None:
        return "—"
    if v >= 1e12:
        return f"{v/1e12:.1f}T"
    if v >= 1e8:
        return f"{v/1e8:.0f}B"
    if v >= 1e4:
        return f"{v/1e4:.0f}M"
    return f"{v:.0f}"


def print_table(results: list[dict], sort_by: str, top_n: int):
    if not results:
        print("无数据。")
        return

    key_map = {
        "rev_growth": "rev_growth", "profit_growth": "profit_growth",
        "roe": "roe", "pe": "pe", "gross_margin": "gross_margin", "rev_3y_cagr": "rev_3y_cagr",
    }
    sort_key = key_map.get(sort_by, "rev_growth")
    reverse = sort_key != "pe"
    sorted_results = sorted(
        results,
        key=lambda x: x.get(sort_key) if x.get(sort_key) is not None else (-9999 if reverse else 9999),
        reverse=reverse,
    )[:top_n]

    labels = {
        "rev_growth": "营收增速(YoY)", "profit_growth": "利润增速(YoY)",
        "roe": "ROE", "pe": "市盈率", "gross_margin": "毛利率", "rev_3y_cagr": "营收3年CAGR",
    }
    label = labels.get(sort_by, sort_by)

    # 显示使用的报告期
    periods = set(r.get("report_period", "") for r in sorted_results if r.get("report_period"))
    period_info = f"年报={','.join(sorted(periods))}" if periods else ""

    print(f"\n{'═' * 105}")
    print(f"  Top {min(top_n, len(sorted_results))} 按 {label} 排名  ({time.strftime('%Y-%m-%d %H:%M')})  {period_info}")
    print(f"{'═' * 105}")

    hdr = (
        f"{'排名':<4} {'代码':<8} {'名称':<10} {'行业':<10} "
        f"{'价格':>7} {'营收YoY':>8} {'利润YoY':>8} {'3yCAGR':>7} "
        f"{'PE':>7} {'PB':>6} {'ROE':>6} {'毛利率':>7} {'距高点':>7}"
    )
    print(hdr)
    print("─" * 105)

    for i, row in enumerate(sorted_results, 1):
        # 数据质量标记
        flags = row.get("dq_flags", [])
        flag_str = (" ⚠️" + ",".join(flags)) if flags else ""

        # 报告期
        rp = row.get("report_period", "") or ""

        line = (
            f"{i:<4} "
            f"{row.get('code', ''):<8} "
            f"{row.get('name', '')[:10]:<10} "
            f"{row.get('industry', '')[:10]:<10} "
            f"{fmt_val(row.get('price'), '.1f'):>7} "
            f"{fmt_val(row.get('rev_growth'), '.1f', '%'):>8} "
            f"{fmt_val(row.get('profit_growth'), '.1f', '%'):>8} "
            f"{fmt_val(row.get('rev_3y_cagr'), '.1f', '%'):>7} "
            f"{fmt_val(row.get('pe'), '.1f'):>7} "
            f"{fmt_val(row.get('pb'), '.2f'):>6} "
            f"{fmt_val(row.get('roe'), '.1f', '%'):>6} "
            f"{fmt_val(row.get('gross_margin'), '.1f', '%'):>7} "
            f"{fmt_val(row.get('from_high_pct'), '.1f', '%'):>7}"
            f"{flag_str}"
        )
        print(line)

    print("─" * 105)
    # 显示有质量标记的股票详情
    flagged = [r for r in sorted_results if r.get("dq_flags")]
    if flagged:
        print("\n  ⚠️ 数据质量提醒：")
        for r in flagged:
            print(f"  {r['code']} {r.get('name','')}: {', '.join(r['dq_flags'])}")
    print(f"  {len(sorted_results)} 只股票  |  — 表数据缺失  |  增速基自最新年报  |  行业来申万分类")


def list_themes():
    print("\n预定义A股主题赛道：")
    for name, info in A_THEMES.items():
        print(f"  {name:<8}  ({len(info['tickers'])} 只)  {info['desc']}")


# ══════════════════════════════════════════════════════════
# 主流程
# ══════════════════════════════════════════════════════════

def collect_tickers(args) -> tuple[list[str], dict[str, str], dict[str, str]]:
    """返回 (tickers, code→name 映射, code→industry 映射)"""
    name_map = {}
    ind_map = {}
    # 先从主题中收集映射
    for theme_name, info in A_THEMES.items():
        for i, tk in enumerate(info["tickers"]):
            name_map[tk] = info["names"][i] if i < len(info["names"]) else tk
            ind_map[tk] = theme_name

    if args.tickers:
        tickers = [t.strip() for t in args.tickers.split(",") if t.strip()]
        # 补齐不在主题中的代码映射
        for tk in tickers:
            if tk not in name_map:
                name_map[tk] = tk
                ind_map[tk] = ""
        return tickers, name_map, ind_map

    tickers = []
    if args.theme:
        for name, info in A_THEMES.items():
            if args.theme in name:
                tickers.extend(info["tickers"])
    else:
        seen = set()
        for info in A_THEMES.values():
            for t in info["tickers"]:
                if t not in seen:
                    tickers.append(t)
                    seen.add(t)
    return tickers, name_map, ind_map


def scan_stock(code: str, name_map: dict[str, str], ind_map: dict[str, str]) -> dict | None:
    """扫描单只A股"""
    try:
        fin = get_financial_growth(code)
        price = get_price_and_pe(code)

        # 合并数据
        data = {
            "code": code,
            "name": name_map.get(code, code),
            "industry": ind_map.get(code, ""),
            "price": price.get("price"),
            "hi52": price.get("hi52"),
            "lo52": price.get("lo52"),
            "from_high_pct": price.get("from_high_pct"),
            **fin,
        }

        # 计算 PE / PB
        if data["shares"] and data["price"] and data["profit_latest"]:
            mkt_cap = data["shares"] * data["price"]
            data["mkt_cap"] = mkt_cap
            if data["profit_latest"] > 0:
                data["pe"] = mkt_cap / data["profit_latest"]
        if data.get("equity_latest") and data["shares"] and data["price"]:
            mkt_cap = data["shares"] * data["price"]
            if data["equity_latest"] > 0:
                data["pb"] = mkt_cap / data["equity_latest"]
        if data["shares"] and data["price"]:
            data["mkt_cap"] = data["shares"] * data["price"]

        # 至少要有增速或ROE数据才返回
        has_data = data.get("rev_growth") or data.get("profit_growth") or data.get("roe")
        return data if has_data else None
    except Exception as e:
        print(f"  ⚠ {code} 扫描失败: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(description="A股业绩增长扫描器（新浪后端）")
    parser.add_argument("--theme", type=str, default=None, help="主题赛道")
    parser.add_argument("--tickers", type=str, default=None, help="自定义代码，逗号分隔")
    parser.add_argument("--industry", type=str, default=None, help="按申万行业筛选（模糊匹配）")
    parser.add_argument("--top", type=int, default=20, help="显示前N名")
    parser.add_argument("--sort", type=str,
                        choices=["rev_growth", "profit_growth", "roe", "pe", "gross_margin", "rev_3y_cagr"],
                        default="rev_growth", help="排序指标")
    parser.add_argument("--list-themes", action="store_true", help="列出预定义主题")
    parser.add_argument("--export", type=str, default=None, help="导出JSON文件")
    args = parser.parse_args()

    if args.list_themes:
        list_themes()
        return

    tickers, name_map, ind_map = collect_tickers(args)
    if not tickers:
        print("没有匹配的股票。用 --list-themes 查看可用主题。")
        return

    info_str = f"主题={args.theme}" if args.theme else f"自定义"
    print(f"\n扫描 {len(tickers)} 只A股 ({info_str})，每只间隔 {DELAY}s ...\n")

    results = []
    for i, code in enumerate(tickers, 1):
        print(f"  [{i}/{len(tickers)}] {code} ...", end=" ", flush=True)
        data = scan_stock(code, name_map, ind_map)
        if data:
            # 行业筛选
            if args.industry:
                ind = data.get("industry", "")
                if args.industry not in ind:
                    print(f"✗ 行业={ind}（不匹配）")
                    time.sleep(DELAY)
                    continue
            results.append(data)
            g = data.get("rev_growth")
            g_str = f"+{g:.0f}%" if g and g > 0 else (f"{g:.0f}%" if g else "—")
            print(f"✓ {data.get('name','')} {data.get('industry','')} 营收YoY={g_str}")
        else:
            print("✗ 无财务数据")
        time.sleep(DELAY)

    if args.export:
        with open(args.export, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        print(f"\n结果已导出 → {args.export}")

    print_table(results, args.sort, args.top)


if __name__ == "__main__":
    main()
