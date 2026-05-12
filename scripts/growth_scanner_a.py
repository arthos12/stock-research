#!/usr/bin/env python3
"""
A股业绩增长扫描器（akshare 后端）

用法:
  python scripts/growth_scanner_a.py                          # 扫描全部预定义板块
  python scripts/growth_scanner_a.py --sector 自动化设备        # 指定申万行业
  python scripts/growth_scanner_a.py --theme AI算力             # 预定义主题赛道
  python scripts/growth_scanner_a.py --tickers 600519,300308   # 自定义股票池
  python scripts/growth_scanner_a.py --top 15                  # 前15名
  python scripts/growth_scanner_a.py --sort profit_growth      # 按利润增速排
  python scripts/growth_scanner_a.py --list-themes             # 列出预定义主题
  python scripts/growth_scanner_a.py --export results.json     # 导出JSON
"""

import argparse
import io
import json
import os
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
os.environ["NO_PROXY"] = "*"

# ══════════════════════════════════════════════════════════
# A股预定义主题赛道（结构性成长方向）
# ══════════════════════════════════════════════════════════
A_THEMES = {
    "AI算力": {
        "tickers": ["300308", "300394", "300502", "300570", "002281", "688981", "603986"],
        "names": ["中际旭创", "天孚通信", "新易盛", "太辰光", "光迅科技", "中芯国际", "兆易创新"],
        "desc": "光模块/光器件/芯片/AI算力基础设施",
    },
    "机器人": {
        "tickers": ["300757", "688017", "002747", "300024", "688165", "603283"],
        "names": ["罗博特科", "绿的谐波", "埃斯顿", "机器人", "埃夫特", "赛腾股份"],
        "desc": "工业机器人/减速器/自动化",
    },
    "半导体": {
        "tickers": ["688981", "002371", "688012", "002049", "603501", "688396", "688536"],
        "names": ["中芯国际", "北方华创", "中微公司", "紫光国微", "韦尔股份", "华润微", "思瑞浦"],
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

DELAY = 0.8  # akshare 请求间隔


def _get_financial_data(code: str) -> dict:
    """从 akshare 获取财务指标"""
    import akshare as ak

    # 获取同花顺财务摘要
    try:
        df = ak.stock_financial_abstract_ths(symbol=code, indicator="按年度")
    except Exception:
        df = None

    result = {
        "code": code,
        "name": "",
        "pe": None, "pb": None, "roe": None,
        "gross_margin": None, "net_margin": None,
        "rev_growth": None, "profit_growth": None,
        "revenue_latest": None, "profit_latest": None,
    }

    if df is None or df.empty:
        return result

    try:
        cols = df.columns.tolist()
        # 同花顺返回的列：['报告期', '营业收入', '净利润', '扣非净利润', ...]
        # 取最近两期有数据的行

        # 找营业收入行
        rev_rows = df[df.iloc[:, 0].astype(str).str.contains("营业总收入|营业收入")]
        profit_rows = df[df.iloc[:, 0].astype(str).str.contains("净利润")]
        deduct_rows = df[df.iloc[:, 0].astype(str).str.contains("扣非")]

        # 营收增速
        if not rev_rows.empty:
            vals = rev_rows.iloc[0, 1:].dropna().values
            vals = [float(v) for v in vals if str(v).replace(".", "").replace("-", "").isdigit()]
            if len(vals) >= 2:
                result["revenue_latest"] = vals[0]
                result["rev_growth"] = (vals[0] / vals[1] - 1) * 100 if vals[1] != 0 else None

        # 利润增速（优先扣非净利润）
        target = deduct_rows if not deduct_rows.empty else profit_rows
        if not target.empty:
            vals = target.iloc[0, 1:].dropna().values
            vals = [float(v) for v in vals if str(v).replace(".", "").replace("-", "").isdigit()]
            if len(vals) >= 2:
                result["profit_latest"] = vals[0]
                result["profit_growth"] = (vals[0] / vals[1] - 1) * 100 if vals[1] != 0 else None
    except Exception:
        pass

    return result


def _get_valuation(code: str) -> dict:
    """获取估值和公司名称"""
    import akshare as ak

    result = {"name": code, "pe": None, "pb": None, "roe": None}
    try:
        # 实时行情
        df = ak.stock_zh_a_spot_em()
        row = df[df["代码"] == code]
        if not row.empty:
            r = row.iloc[0]
            result["name"] = r.get("名称", code)
            result["pe"] = _safe_float(r.get("市盈率-动态"))
            result["pb"] = _safe_float(r.get("市净率"))

        # ROE from financial indicator
        try:
            df2 = ak.stock_financial_analysis_indicator(symbol=code)
            if not df2.empty:
                latest = df2.iloc[0]
                result["roe"] = _safe_float(latest.get("净资产收益率"))
                result["gross_margin"] = _safe_float(latest.get("销售毛利率"))
                result["net_margin"] = _safe_float(latest.get("销售净利率"))
        except Exception:
            pass
    except Exception:
        pass

    return result


def _safe_float(v):
    if v is None or v == "" or v == "-":
        return None
    try:
        return float(v)
    except (ValueError, TypeError):
        return None


def scan_stock(code: str) -> dict | None:
    """扫描单只A股"""
    try:
        fin = _get_financial_data(code)
        val = _get_valuation(code)
        return {**fin, **{k: v for k, v in val.items() if v is not None or fin.get(k) is None}}
    except Exception as e:
        print(f"  ⚠ {code} 失败: {e}")
        return None


def fmt_val(v, fmt_spec, suffix=""):
    if v is None:
        return "—"
    try:
        return format(v, fmt_spec) + suffix
    except (ValueError, TypeError):
        return str(v)


def print_table(results: list[dict], sort_by: str, top_n: int):
    if not results:
        print("无数据。")
        return

    key_map = {
        "rev_growth": "rev_growth",
        "profit_growth": "profit_growth",
        "roe": "roe",
        "pe": "pe",
    }
    sort_key = key_map.get(sort_by, "rev_growth")
    reverse = sort_key != "pe"  # PE越小越好
    sorted_results = sorted(
        results,
        key=lambda x: x.get(sort_key) if x.get(sort_key) is not None else (-9999 if reverse else 9999),
        reverse=reverse,
    )[:top_n]

    labels = {
        "rev_growth": "营收增速(YoY)", "profit_growth": "利润增速(YoY)",
        "roe": "ROE", "pe": "市盈率",
    }
    label = labels.get(sort_by, sort_by)

    print(f"\n{'═' * 90}")
    print(f"  Top {min(top_n, len(sorted_results))} 按 {label} 排名  ({time.strftime('%Y-%m-%d %H:%M')})")
    print(f"{'═' * 90}")

    hdr = f"{'排名':<4} {'代码':<8} {'名称':<12} {'营收YoY':>8} {'利润YoY':>8} {'PE':>7} {'PB':>6} {'ROE':>6} {'毛利率':>7}"
    print(hdr)
    print("─" * 90)

    for i, row in enumerate(sorted_results, 1):
        line = (
            f"{i:<4} "
            f"{row.get('code', ''):<8} "
            f"{row.get('name', '')[:12]:<12} "
            f"{fmt_val(row.get('rev_growth'), '.1f', '%'):>8} "
            f"{fmt_val(row.get('profit_growth'), '.1f', '%'):>8} "
            f"{fmt_val(row.get('pe'), '.1f'):>7} "
            f"{fmt_val(row.get('pb'), '.2f'):>6} "
            f"{fmt_val(row.get('roe'), '.1f', '%'):>6} "
            f"{fmt_val(row.get('gross_margin'), '.1f', '%'):>7}"
        )
        print(line)

    print("─" * 90)
    print(f"  {len(sorted_results)} 只股票  |  — 表示数据缺失  |  增速基于最近可获取年报")


def list_themes():
    print("\n预定义A股主题赛道：")
    for name, info in A_THEMES.items():
        print(f"  {name:<8}  ({len(info['tickers'])} 只)  {info['desc']}")


def collect_tickers(args) -> list[str]:
    if args.tickers:
        return [t.strip() for t in args.tickers.split(",") if t.strip()]

    tickers = []
    if args.theme:
        for theme_name, info in A_THEMES.items():
            if args.theme in theme_name:
                tickers.extend(info["tickers"])
    else:
        # 默认全部主题
        seen = set()
        for info in A_THEMES.values():
            for t in info["tickers"]:
                if t not in seen:
                    tickers.append(t)
                    seen.add(t)
    return tickers


def main():
    parser = argparse.ArgumentParser(description="A股业绩增长扫描器")
    parser.add_argument("--theme", type=str, default=None, help="主题赛道（如 'AI算力'）")
    parser.add_argument("--tickers", type=str, default=None, help="自定义代码，逗号分隔")
    parser.add_argument("--top", type=int, default=20, help="显示前N名")
    parser.add_argument("--sort", type=str, choices=["rev_growth", "profit_growth", "roe", "pe"],
                        default="rev_growth", help="排序指标")
    parser.add_argument("--list-themes", action="store_true", help="列出预定义主题")
    parser.add_argument("--export", type=str, default=None, help="导出JSON文件")
    args = parser.parse_args()

    if args.list_themes:
        list_themes()
        return

    tickers = collect_tickers(args)
    if not tickers:
        print("没有匹配的股票。用 --list-themes 查看可用主题。")
        return

    info_str = f"主题={args.theme}" if args.theme else f"股票池"
    print(f"\n扫描 {len(tickers)} 只A股 ({info_str})，每只间隔 {DELAY}s ...\n")

    results = []
    for i, code in enumerate(tickers, 1):
        print(f"  [{i}/{len(tickers)}] {code} ...", end=" ", flush=True)
        data = scan_stock(code)
        if data and (data.get("rev_growth") is not None or data.get("profit_growth") is not None):
            results.append(data)
            g = data.get("rev_growth")
            g_str = f"+{g:.0f}%" if g and g > 0 else (f"{g:.0f}%" if g else "—")
            print(f"✓ {data.get('name', '')} 营收YoY={g_str}")
        elif data:
            results.append(data)
            print(f"✓ {data.get('name', '')} (财务数据不全)")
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
