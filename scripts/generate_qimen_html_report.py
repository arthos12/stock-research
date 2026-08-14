# -*- coding: utf-8 -*-
"""
generate_qimen_html_report.py — 奇门月度预测 HTML 报告生成器

支持两种模式：
  1. 传统模式（单 JSON）：
       python scripts/generate_qimen_html_report.py \
           --input data/qimen_monthly_xxx.json \
           --output docs/qimen_monthly_backtest_xxx.html
  2. 三层校验模式（上证 + 科创50 双 JSON）：
       python scripts/generate_qimen_html_report.py \
           --sh-input data/qimen_monthly_sh_YYYYMMDD.json \
           --kc50-input data/qimen_monthly_kc50_YYYYMMDD.json \
           --output docs/qimen_monthly_backtest_kc50_v2_YYYYMMDD.html
"""
import json
import argparse
from pathlib import Path
from collections import defaultdict
from datetime import datetime

INDEX_NAMES = {
    "sh000001": "上证指数",
    "sh000688": "科创50",
    "sz399006": "创业板指",
    "sh000300": "沪深300",
}

LABEL_RANGE = {
    "强机会": "+3% ~ +6% 或更高",
    "机会": "+1% ~ +3%",
    "偏多": "0% ~ +2%",
    "偏多震荡": "-1% ~ +2%",
    "中性震荡": "-1.5% ~ +1.5%",
    "偏空震荡": "-2% ~ 0%",
    "偏空": "-2% ~ -1%",
    "高风险": "-3% ~ -6%",
    "强风险": "-4% 以下",
}


def hit_rate(results):
    if not results:
        return 0.0
    score = sum(1 if r["verdict"] == "HIT" else 0.5 if r["verdict"] == "HALF" else 0 for r in results)
    return score / len(results)


def directional_accuracy(results):
    valid = [r for r in results if r["predicted"] != "震荡" and r.get("actual") is not None]
    if not valid:
        return 0.0, 0
    hits = sum(1 for r in valid if r["verdict"] == "HIT")
    return hits / len(valid), len(valid)


def analyze_errors(backtest_results):
    analysis = {
        "total": len(backtest_results),
        "hit": sum(1 for r in backtest_results if r["verdict"] == "HIT"),
        "half": sum(1 for r in backtest_results if r["verdict"] == "HALF"),
        "miss": sum(1 for r in backtest_results if r["verdict"] == "MISS"),
    }
    false_bull = false_bear = false_sideways = missed_direction = 0
    for r in backtest_results:
        if r["verdict"] != "MISS":
            continue
        p, a = r["predicted"], r["actual"]
        if p == "涨" and a == "跌":
            false_bull += 1
        elif p == "跌" and a == "涨":
            false_bear += 1
        elif p == "震荡" and a in ("涨", "跌"):
            false_sideways += 1
        elif p in ("涨", "跌") and a == "震荡":
            missed_direction += 1
    analysis.update({
        "false_bull": false_bull,
        "false_bear": false_bear,
        "false_sideways": false_sideways,
        "missed_direction": missed_direction,
    })
    by_elem = defaultdict(lambda: {"total": 0, "hit": 0, "half": 0, "miss": 0})
    for r in backtest_results:
        elem = r["yongshen_elem"]
        by_elem[elem]["total"] += 1
        if r["verdict"] == "HIT":
            by_elem[elem]["hit"] += 1
        elif r["verdict"] == "HALF":
            by_elem[elem]["half"] += 1
        else:
            by_elem[elem]["miss"] += 1
    analysis["by_elem"] = dict(by_elem)
    with_aff = [r for r in backtest_results if r["afflictions"]]
    without_aff = [r for r in backtest_results if not r["afflictions"]]
    analysis["with_aff_hit_rate"] = hit_rate(with_aff) if with_aff else 0
    analysis["without_aff_hit_rate"] = hit_rate(without_aff) if without_aff else 0
    analysis["with_aff_n"] = len(with_aff)
    analysis["without_aff_n"] = len(without_aff)
    return analysis


def badge(verdict):
    cls = {"HIT": "badge-hit", "HALF": "badge-half", "MISS": "badge-miss"}.get(verdict, "badge-na")
    return f'<span class="badge {cls}">{verdict}</span>'


def env_badge(label):
    cls = {
        "支持": "badge-hit",
        "中性": "badge-na",
        "承压": "badge-miss",
        "未知": "badge-na",
    }.get(label, "badge-na")
    return f'<span class="badge {cls}">{label}</span>'


def sentiment_badge(label):
    cls = {
        "偏强": "badge-hit",
        "中性": "badge-na",
        "偏弱": "badge-miss",
        "数据缺失": "badge-na",
    }.get(label, "badge-na")
    return f'<span class="badge {cls}">{label}</span>'


def score_class(score):
    if score >= 7:
        return "score-high"
    if score >= 5:
        return "score-mid"
    return "score-low"


def display_dir(d):
    return "横盘" if d == "震荡" else d


def display_dir_with_strength(direction, strength, rating_label):
    """结合方向与标签生成更直观的描述。"""
    if direction == "涨":
        return "涨"
    if direction == "跌":
        return "跌"
    if "偏多" in rating_label:
        return "横盘偏多"
    if "偏空" in rating_label:
        return "横盘偏空"
    return "横盘"


def build_layer3_html(sh_data, kc50_data):
    """生成三层校验 HTML 报告。"""
    sh_meta = sh_data.get("meta", {})
    kc_meta = kc50_data.get("meta", {})
    threshold = kc_meta.get("threshold", 2.0)

    version_info = (
        f"预测脚本：{kc_meta.get('script_name', 'qimen_monthly.py')} "
        f"{kc_meta.get('script_version', 'v11')} | "
        f"预测生成时间：{kc_meta.get('generated_at', '未知')} | "
        f"阈值：±{threshold}% | 月起盘：{kc_meta.get('month_start', 'fixed')}"
    )

    sh_backtest = {r["month_key"]: r for r in sh_data.get("backtest", [])}
    kc_backtest = kc50_data.get("backtest", [])
    kc_forecast = kc50_data.get("forecast", [])

    analysis = analyze_errors(kc_backtest)
    hr = hit_rate(kc_backtest)
    da, da_n = directional_accuracy(kc_backtest)

    # 汇总卡片
    summary_boxes = f"""
    <div class="summary-box">
        <div class="label">科创50 综合命中率</div>
        <div class="value">{hr*100:.1f}%</div>
        <div class="label">方向 {da*100:.1f}% (n={da_n})</div>
    </div>"""

    # v9 基线对比
    baseline_box = f"""
    <div class="summary-box">
        <div class="label">v9 基线方向准确率</div>
        <div class="value">73.3%</div>
        <div class="label">改造后 {da*100:.1f}% ({"↑" if da > 0.733 else "↓" if da < 0.733 else "="})</div>
    </div>"""

    # 三层校验汇总表
    layer3_rows = ""
    for r in kc_backtest:
        sh_r = sh_backtest.get(r["month_key"], {})
        sh_label = sh_r.get("sh_environment_label", "未知")
        sh_score = sh_r.get("score_0_10", "-")
        us_label = r.get("us_tech_sentiment", "数据缺失")
        us_avg = r.get("us_tech_avg_return")
        us_str = f"{us_avg:+.2f}%" if us_avg is not None else "N/A"
        original_label = r.get("rating_label", "未知")
        label = original_label
        model_dir = display_dir_with_strength(r["predicted"], r.get("strength"), label)
        ret = r.get("actual_return")
        ret_str = f"{ret:+.1f}%" if ret is not None else "N/A"
        actual = r.get("actual") or "N/A"
        filters = []
        if r.get("sh_filter") and r["sh_filter"] not in ("中性", "支持"):
            filters.append(r["sh_filter"])
        if r.get("us_filter") and r["us_filter"] not in ("中性", "偏强维持"):
            filters.append(r["us_filter"])
        filter_str = "、".join(filters) if filters else "-"
        layer3_rows += f"""
        <tr>
            <td>{r['month_key']}</td>
            <td>{env_badge(sh_label)} ({sh_score}分)</td>
            <td>{sentiment_badge(us_label)} {us_str}</td>
            <td>{display_dir(r['predicted'])} ({label})</td>
            <td>{model_dir}</td>
            <td>{filter_str}</td>
            <td>{display_dir(actual)} {ret_str}</td>
            <td>{badge(r['verdict'])}</td>
        </tr>"""

    # 未来预测表（带上证环境、美股情绪）
    forecast_rows = ""
    for r in kc_forecast:
        sh_r = sh_backtest.get(r["month_key"], {})
        sh_label = sh_r.get("sh_environment_label", "未知")
        us_label = r.get("us_tech_sentiment", "数据缺失")
        us_avg = r.get("us_tech_avg_return")
        us_str = f"{us_avg:+.2f}%" if us_avg is not None else "N/A"
        label = r.get("rating_label", "未知")
        model_dir = display_dir_with_strength(r["direction"], r.get("strength"), label)
        p_up = r.get("p_up", 0.0)
        p_down = r.get("p_down", 0.0)
        aff = ",".join(r["afflictions"]) if r.get("afflictions") else "无"
        forecast_rows += f"""
        <tr>
            <td>{r['month_key']}</td>
            <td>{r.get('month_pillar', '')}</td>
            <td>{r.get('yongshen_palace', '')}</td>
            <td>{r.get('door') or '-'}</td>
            <td>{env_badge(sh_label)}</td>
            <td>{sentiment_badge(us_label)} {us_str}</td>
            <td>{model_dir}</td>
            <td><span class="{score_class(r['score_0_10'])}">{r['score_0_10']} / {label}</span></td>
            <td>{LABEL_RANGE.get(label, '未知')}</td>
            <td>{p_up*100:.0f}% / {p_down*100:.0f}%</td>
            <td>{aff}</td>
        </tr>"""

    # 科创50逐月明细
    detail_rows = ""
    for r in kc_backtest:
        aff = ",".join(r["afflictions"]) if r.get("afflictions") else "无"
        ret = r.get("actual_return")
        ret_str = f"{ret:+.1f}%" if ret is not None else "N/A"
        actual = r.get("actual") or "N/A"
        verdict = r.get("verdict", "N/A")
        label = r.get("rating_label", "未知")
        model_dir = display_dir_with_strength(r["predicted"], r.get("strength"), label)
        detail_rows += f"""
        <tr>
            <td>{r['month_key']}</td>
            <td><span class="{score_class(r['score_0_10'])}">{r['score_0_10']} / {label}</span></td>
            <td>{model_dir}</td>
            <td>{LABEL_RANGE.get(label, '未知')}</td>
            <td>{r.get('reason', '')}</td>
            <td>{display_dir(actual)} {ret_str}</td>
            <td>{badge(verdict)}</td>
        </tr>"""

    # 问题分析
    elem_rows = ""
    for elem, stat in sorted(analysis["by_elem"].items()):
        hr_elem = (stat["hit"] + 0.5 * stat["half"]) / stat["total"] if stat["total"] else 0
        elem_rows += f"""
        <tr><td>{elem}宫</td><td>{hr_elem*100:.1f}%</td><td>{stat['hit']}</td><td>{stat['half']}</td><td>{stat['miss']}</td></tr>"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>奇门遁甲三层校验预测报告 - 上证环境 × 美股科技情绪 × 科创50（2025-2027）</title>
    <style>
        :root {{
            --bg: #f7f8fa;
            --card: #ffffff;
            --text: #1f2937;
            --muted: #6b7280;
            --border: #e5e7eb;
            --hit: #10b981;
            --half: #f59e0b;
            --miss: #ef4444;
            --na: #9ca3af;
            --primary: #2563eb;
            --warning-bg: #fffbeb;
            --warning-border: #fbbf24;
        }}
        * {{ box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, "PingFang SC", "Microsoft YaHei", sans-serif;
            background: var(--bg);
            color: var(--text);
            line-height: 1.7;
            margin: 0;
            padding: 0;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            padding: 32px 24px;
        }}
        header {{
            background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%);
            color: #fff;
            padding: 40px 32px;
            border-radius: 16px;
            margin-bottom: 32px;
            box-shadow: 0 10px 25px rgba(37, 99, 235, 0.18);
        }}
        header h1 {{ margin: 0 0 12px; font-size: 28px; }}
        header p {{ margin: 0; opacity: 0.9; font-size: 15px; }}
        .card {{
            background: var(--card);
            border-radius: 12px;
            padding: 28px;
            margin-bottom: 24px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.06);
            border: 1px solid var(--border);
        }}
        h2 {{
            margin: 0 0 18px;
            font-size: 20px;
            color: #111827;
            border-left: 4px solid var(--primary);
            padding-left: 12px;
        }}
        h3 {{
            margin: 28px 0 12px;
            font-size: 17px;
            color: #374151;
        }}
        p {{ margin: 10px 0; }}
        .muted {{ color: var(--muted); font-size: 14px; }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 14px;
            font-size: 13px;
        }}
        th, td {{
            padding: 10px 8px;
            border: 1px solid var(--border);
            text-align: left;
            vertical-align: top;
        }}
        th {{
            background: #f9fafb;
            font-weight: 600;
            color: #374151;
            white-space: nowrap;
        }}
        tr:nth-child(even) td {{ background: #fafafa; }}
        tr:hover td {{ background: #f0f7ff; }}
        .badge {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            color: #fff;
            white-space: nowrap;
        }}
        .badge-hit {{ background: var(--hit); }}
        .badge-half {{ background: var(--half); color: #422006; }}
        .badge-miss {{ background: var(--miss); }}
        .badge-na {{ background: var(--na); }}
        .score-high {{ color: #047857; font-weight: 700; }}
        .score-mid {{ color: #b45309; font-weight: 700; }}
        .score-low {{ color: #b91c1c; font-weight: 700; }}
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 18px;
            margin-top: 16px;
        }}
        .summary-box {{
            background: #f8fafc;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 18px;
            text-align: center;
        }}
        .summary-box .value {{
            font-size: 28px;
            font-weight: 800;
            color: var(--primary);
            margin: 6px 0;
        }}
        .summary-box .label {{
            font-size: 13px;
            color: var(--muted);
        }}
        .warning {{
            background: var(--warning-bg);
            border: 1px solid var(--warning-border);
            border-radius: 10px;
            padding: 18px;
            margin-top: 18px;
        }}
        .warning strong {{ color: #92400e; }}
        code {{
            background: #f3f4f6;
            padding: 2px 6px;
            border-radius: 4px;
            font-family: "SFMono-Regular", Consolas, monospace;
            font-size: 13px;
        }}
        .two-col {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 24px;
        }}
        @media (max-width: 900px) {{
            .two-col {{ grid-template-columns: 1fr; }}
            th, td {{ padding: 10px 8px; font-size: 13px; }}
        }}
        .section-note {{
            background: #eff6ff;
            border-left: 4px solid var(--primary);
            padding: 14px 16px;
            border-radius: 6px;
            margin: 16px 0;
            font-size: 14px;
        }}
        footer {{
            text-align: center;
            color: var(--muted);
            font-size: 13px;
            margin-top: 40px;
            padding-bottom: 24px;
        }}
        .layer3-diagram {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 18px;
            margin: 20px 0;
        }}
        .layer-box {{
            background: #f8fafc;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 20px;
        }}
        .layer-box h4 {{
            margin: 0 0 10px;
            color: var(--primary);
            font-size: 16px;
        }}
    </style>
</head>
<body>
<div class="container">
    <header>
        <h1>奇门遁甲三层校验月度预测报告</h1>
        <p>上证环境 × 美股科技情绪 × 科创50盘面 · 2025-01 至 2026-07 回测 · 2026-08 至 2027-12 预测 · 阈值 ±{threshold}%</p>
    </header>

    <div class="card">
        <h2>三层校验框架说明</h2>
        <div class="layer3-diagram">
            <div class="layer-box">
                <h4>Layer 1：上证指数（β 过滤器）</h4>
                <p>输出市场环境标签：支持 / 中性 / 承压。仅作风险过滤，不输出月度方向。</p>
                <p class="muted">当上证环境为"承压"时，科创50强机会/机会降级为偏多。</p>
            </div>
            <div class="layer-box">
                <h4>Layer 2：美股科技情绪锚</h4>
                <p>标的：QQQ / SOXX / NVDA。计算上月等权平均收益。</p>
                <p class="muted">&gt;+3% 偏强 | -3%~+3% 中性 | &lt;-3% 偏弱。偏弱时科创50多头信号降权。</p>
            </div>
            <div class="layer-box">
                <h4>Layer 3：科创50自身盘面</h4>
                <p>主预测标的，输出月度方向 + 0-10 评分 + rating_label + empirical 概率。</p>
                <p class="muted">驱动：国产替代、半导体周期、AI算力需求、流动性。</p>
            </div>
        </div>
    </div>

    <div class="card">
        <h2>命中率汇总</h2>
        <div class="summary-grid">
            {summary_boxes}
            {baseline_box}
        </div>
        <div class="section-note">
            改造后科创50方向准确率 {da*100:.1f}%（n={da_n}），v9 基线为 73.3%。
            模型整体定位为<strong>风险偏好参考</strong>，不单独作为交易信号。
        </div>
    </div>

    <div class="card">
        <h2>三层校验汇总表（回测期）</h2>
        <table>
            <tr>
                <th>月份</th>
                <th>上证环境</th>
                <th>美股科技情绪</th>
                <th>科创50原始信号</th>
                <th>综合判断</th>
                <th>过滤标记</th>
                <th>实际收益</th>
                <th>判定</th>
            </tr>
            {layer3_rows}
        </table>
    </div>

    <div class="card">
        <h2>未来预测（2026-08 ~ 2027-12）</h2>
        <table>
            <tr>
                <th>月份</th>
                <th>月柱</th>
                <th>用神宫</th>
                <th>门</th>
                <th>上证环境</th>
                <th>美股情绪</th>
                <th>综合判断</th>
                <th>评分/标签</th>
                <th>幅度区间</th>
                <th>P(涨)/P(跌)</th>
                <th>四害</th>
            </tr>
            {forecast_rows}
        </table>
    </div>

    <div class="card">
        <h2>科创50 逐月明细</h2>
        <table>
            <tr>
                <th>月份</th>
                <th>评分/标签</th>
                <th>模型判断</th>
                <th>幅度区间</th>
                <th>关键信号</th>
                <th>实际收益</th>
                <th>判定</th>
            </tr>
            {detail_rows}
        </table>
    </div>

    <div class="card">
        <h2>主要问题分析</h2>
        <table>
            <tr><th>问题</th><th>说明</th></tr>
            <tr><td>假多（预测涨实际跌）</td><td>{analysis['false_bull']} 次</td></tr>
            <tr><td>假空（预测跌实际涨）</td><td>{analysis['false_bear']} 次</td></tr>
            <tr><td>横盘误判为方向</td><td>{analysis['false_sideways']} 次</td></tr>
            <tr><td>方向误判为横盘</td><td>{analysis['missed_direction']} 次</td></tr>
        </table>
        <h3>分用神宫五行命中率</h3>
        <table>
            <tr><th>用神宫五行</th><th>综合命中率</th><th>HIT</th><th>HALF</th><th>MISS</th></tr>
            {elem_rows}
        </table>
        <h3>四害影响</h3>
        <p>有四害：{analysis['with_aff_hit_rate']*100:.1f}% (n={analysis['with_aff_n']})</p>
        <p>无四害：{analysis['without_aff_hit_rate']*100:.1f}% (n={analysis['without_aff_n']})</p>
    </div>

    <div class="card">
        <h2>校验提醒</h2>
        <div class="warning">
            <strong>重要声明：</strong>以上术数输出仅作<strong>风险偏好参考</strong>，必须叠加宏观流动性、估值、技术面、基本面交叉验证，不可单独交易。
        </div>
        <ul>
            <li>上证环境仅作为 β 过滤器，不替代科创50自身产业逻辑和估值判断。</li>
            <li>美股科技股只是情绪锚，不替代 A 股自身产业逻辑。</li>
            <li>模型命中率不满足交易信号标准，请勿直接用于仓位决策。</li>
            <li>所有幅度区间与 empirical 概率均为历史经验值，不可外推为交易概率。</li>
        </ul>
    </div>

    <footer>
        {version_info}<br>
        报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')} · 数据来源：data/index_monthly_prices.json / data/us_tech_monthly_prices.json · 生成脚本：scripts/generate_qimen_html_report.py
    </footer>
</div>
</body>
</html>"""
    return html


def build_legacy_html(data):
    """保留传统单 JSON 报告生成逻辑（与原版基本一致）。"""
    meta = data.get("meta", {})
    month_start = meta.get("month_start", "fixed")
    ensemble = meta.get("ensemble", False)
    seasonal = meta.get("seasonal", False)
    refined_kongwang = meta.get("refined_kongwang", False)
    threshold = meta.get("threshold", 2.0)

    flag_parts = []
    if month_start == "solar_term":
        flag_parts.append("节气月起盘")
    if ensemble:
        flag_parts.append("多用神投票")
    if seasonal:
        flag_parts.append("月令旺衰")
    if refined_kongwang:
        flag_parts.append("细化空亡")
    flag_str = " + ".join(flag_parts) if flag_parts else "v10 默认配置（等价 v9）"

    version_info = (
        f"预测脚本：{meta.get('script_name', 'qimen_monthly.py')} "
        f"{meta.get('script_version', 'v11')} | "
        f"预测生成时间：{meta.get('generated_at', '未知')} | "
        f"阈值：±{threshold}% | 月起盘：{month_start} | "
        f"实验开关：{flag_str}"
    )

    backtest = data.get("backtest", [])
    forecast = data.get("forecast", [])

    symbol_order = ["sh000001", "sh000300", "sh000688", "sz399006"]
    symbols = sorted({r["symbol"] for r in backtest + forecast},
                     key=lambda s: symbol_order.index(s) if s in symbol_order else 999)

    symbol_names = [INDEX_NAMES.get(s, s) for s in symbols]
    symbol_title = " + ".join(symbol_names)
    has_large = any(s in ("sh000001", "sh000300") for s in symbols)
    has_growth = any(s in ("sh000688", "sz399006") for s in symbols)

    analysis = analyze_errors(backtest)
    hr = hit_rate(backtest)
    da, da_n = directional_accuracy(backtest)

    summary_boxes = ""
    for sym in symbols:
        sub = [r for r in backtest if r["symbol"] == sym]
        hr_sym = hit_rate(sub)
        da_sym, da_n_sym = directional_accuracy(sub)
        name = INDEX_NAMES.get(sym, sym)
        note = "（仅评分）" if sym in ("sh000001", "sh000300") else ""
        summary_boxes += f"""
        <div class="summary-box">
            <div class="label">{name} 综合命中率{note}</div>
            <div class="value">{hr_sym*100:.1f}%</div>
            <div class="label">方向 {da_sym*100:.1f}% (n={da_n_sym})</div>
        </div>"""

    summary_table_rows = ""
    for sym in symbols:
        sub = [r for r in backtest if r["symbol"] == sym]
        hr_sym = hit_rate(sub)
        da_sym, da_n_sym = directional_accuracy(sub)
        name = INDEX_NAMES.get(sym, sym)
        summary_table_rows += f"""
        <tr><td>{name}</td><td>{hr_sym*100:.1f}%</td><td>{da_sym*100:.1f}%</td><td>{da_n_sym}</td></tr>"""

    detail_sections = ""
    for sym in symbols:
        sub = [r for r in backtest if r["symbol"] == sym]
        if not sub:
            continue
        name = INDEX_NAMES.get(sym, sym)
        rows = ""
        for r in sub:
            aff = ",".join(r["afflictions"]) if r.get("afflictions") else "无"
            ret = r.get("actual_return")
            ret_str = f"{ret:+.1f}%" if ret is not None else "N/A"
            actual = r.get("actual") or "N/A"
            verdict = r.get("verdict", "N/A")
            label = r.get("rating_label", "未知")
            range_str = LABEL_RANGE.get(label, "未知")
            model_dir = display_dir_with_strength(r["predicted"], r.get("strength"), label)
            rows += f"""
            <tr>
                <td>{r['month_key']}</td>
                <td><span class="{score_class(r['score_0_10'])}">{r['score_0_10']} / {label}</span></td>
                <td>{model_dir}</td>
                <td>{range_str}</td>
                <td>{r.get('reason', '')}</td>
                <td>{display_dir(actual)} {ret_str}</td>
                <td>{badge(verdict)}</td>
            </tr>"""

        downgrade_note = ""
        if sym in ("sh000001", "sh000300"):
            downgrade_note = '<p class="muted">上证指数/沪深300 已被降级为"仅输出评分，不判月度方向"，因此方向预测数为 0，命中率主要由评分与横盘判定贡献。</p>'

        detail_sections += f"""
        <div class="card">
            <h2>{name} 逐月明细（2025-01 ~ 2026-07）</h2>
            {downgrade_note}
            <table>
                <tr>
                    <th>月份</th><th>评分/标签</th><th>模型判断</th><th>幅度区间</th>
                    <th>关键信号</th><th>实际收益</th><th>判定</th>
                </tr>
                {rows}
            </table>
        </div>"""

    forecast_sections = ""
    if forecast:
        forecast_rows = ""
        for r in forecast:
            aff = ",".join(r["afflictions"]) if r.get("afflictions") else "无"
            label = r.get("rating_label", "未知")
            range_str = LABEL_RANGE.get(label, "未知")
            model_dir = display_dir_with_strength(r["direction"], r.get("strength"), label)
            p_up = r.get("p_up", 0.0)
            p_down = r.get("p_down", 0.0)
            forecast_rows += f"""
            <tr>
                <td>{r['month_key']}</td>
                <td>{INDEX_NAMES.get(r['symbol'], r['symbol'])}</td>
                <td>{r.get('month_pillar', '')}</td>
                <td>{r.get('yongshen_palace', '')}</td>
                <td>{r.get('door') or '-'}</td>
                <td>{model_dir}</td>
                <td><span class="{score_class(r['score_0_10'])}">{r['score_0_10']} / {label}</span></td>
                <td>{range_str}</td>
                <td>{r.get('reason', '')}</td>
                <td>{p_up*100:.0f}% / {p_down*100:.0f}%</td>
                <td>{aff}</td>
            </tr>"""

        forecast_sections = f"""
        <div class="card">
            <h2>未来预测（2026-08 ~ 2027-12）</h2>
            <table>
                <tr>
                    <th>月份</th><th>指数</th><th>月柱</th><th>用神宫</th><th>门</th>
                    <th>模型判断</th><th>评分/标签</th><th>幅度区间</th>
                    <th>关键信号</th><th>P(涨)/P(跌)</th><th>四害</th>
                </tr>
                {forecast_rows}
            </table>
        </div>"""

    # 未来 3 个月重点高亮
    next3_months_section = ""
    if forecast:
        next3_rows = ""
        next3_by_sym = {}
        for r in forecast:
            next3_by_sym.setdefault(r["symbol"], []).append(r)
        for sym in symbols:
            for r in next3_by_sym.get(sym, [])[:3]:
                aff = ",".join(r["afflictions"]) if r.get("afflictions") else "无"
                label = r.get("rating_label", "未知")
                range_str = LABEL_RANGE.get(label, "未知")
                model_dir = display_dir_with_strength(r["direction"], r.get("strength"), label)
                p_up = r.get("p_up", 0.0)
                p_down = r.get("p_down", 0.0)
                next3_rows += f"""
                <tr>
                    <td><strong>{r['month_key']}</strong></td>
                    <td>{INDEX_NAMES.get(r['symbol'], r['symbol'])}</td>
                    <td>{r.get('month_pillar', '')}</td>
                    <td>{r.get('yongshen_palace', '')}</td>
                    <td>{r.get('door') or '-'}</td>
                    <td>{model_dir}</td>
                    <td><span class="{score_class(r['score_0_10'])}">{r['score_0_10']} / {label}</span></td>
                    <td>{range_str}</td>
                    <td>{r.get('reason', '')}</td>
                    <td>{p_up*100:.0f}% / {p_down*100:.0f}%</td>
                    <td>{aff}</td>
                </tr>"""

        # 简单趋势序列摘要
        trend_notes = []
        for sym in symbols:
            sub = next3_by_sym.get(sym, [])[:3]
            if not sub:
                continue
            dirs = [display_dir_with_strength(r["direction"], r.get("strength"), r.get("rating_label", "未知")) for r in sub]
            scores = [r["score_0_10"] for r in sub]
            avg_score = sum(scores) / len(scores) if scores else 0
            name = INDEX_NAMES.get(sym, sym)
            trend_notes.append(f"<li><strong>{name}</strong>：{' → '.join(dirs)}；3 个月平均评分 {avg_score:.1f}/10</li>")
        trend_html = "\n".join(trend_notes)

        next3_months_section = f"""
        <div class="card" style="border-left: 4px solid #2563eb;">
            <h2>🔭 未来 3 个月重点</h2>
            <p>以下取每个指数预测序列的前 3 个月（{forecast[0]['month_key'] if forecast else 'N/A'} 起）单独高亮：</p>
            <table>
                <tr>
                    <th>月份</th><th>指数</th><th>月柱</th><th>用神宫</th><th>门</th>
                    <th>模型判断</th><th>评分/标签</th><th>幅度区间</th>
                    <th>关键信号</th><th>P(涨)/P(跌)</th><th>四害</th>
                </tr>
                {next3_rows}
            </table>
            <div class="section-note">
                <strong>3 个月趋势序列：</strong>
                <ul>
                    {trend_html}
                </ul>
            </div>
        </div>"""

    elem_rows = ""
    for elem, stat in sorted(analysis["by_elem"].items()):
        hr_elem = (stat["hit"] + 0.5 * stat["half"]) / stat["total"] if stat["total"] else 0
        elem_rows += f"""
        <tr><td>{elem}宫</td><td>{hr_elem*100:.1f}%</td><td>{stat['hit']}</td><td>{stat['half']}</td><td>{stat['miss']}</td></tr>"""

    detail_summary_rows = ""
    for sym in symbols:
        sub = [r for r in backtest if r["symbol"] == sym]
        hit = sum(1 for r in sub if r["verdict"] == "HIT")
        half = sum(1 for r in sub if r["verdict"] == "HALF")
        miss = sum(1 for r in sub if r["verdict"] == "MISS")
        hr_sym = hit_rate(sub)
        da_sym, da_n_sym = directional_accuracy(sub)
        name = INDEX_NAMES.get(sym, sym)
        detail_summary_rows += f"""
        <tr><td>{name}</td><td>{hr_sym*100:.1f}%</td><td>{da_sym*100:.1f}%</td><td>{hit}</td><td>{half}</td><td>{miss}</td></tr>"""

    total_hit = analysis["hit"]
    total_half = analysis["half"]
    total_miss = analysis["miss"]

    special_notes = ""
    if has_large:
        special_notes += "<li>上证指数/沪深300 仅输出评分与风险提示，不判月度方向（v9 降级决策）。</li>"
    if has_growth:
        special_notes += "<li>科创50/创业板指 输出方向判断，但命中率仍仅作风险偏好参考。</li>"

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>奇门遁甲月度预测报告 - {symbol_title}（2025-2027）</title>
    <style>
        :root {{
            --bg: #f7f8fa;
            --card: #ffffff;
            --text: #1f2937;
            --muted: #6b7280;
            --border: #e5e7eb;
            --hit: #10b981;
            --half: #f59e0b;
            --miss: #ef4444;
            --na: #9ca3af;
            --primary: #2563eb;
            --warning-bg: #fffbeb;
            --warning-border: #fbbf24;
        }}
        * {{ box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, "PingFang SC", "Microsoft YaHei", sans-serif;
            background: var(--bg);
            color: var(--text);
            line-height: 1.7;
            margin: 0;
            padding: 0;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            padding: 32px 24px;
        }}
        header {{
            background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%);
            color: #fff;
            padding: 40px 32px;
            border-radius: 16px;
            margin-bottom: 32px;
            box-shadow: 0 10px 25px rgba(37, 99, 235, 0.18);
        }}
        header h1 {{ margin: 0 0 12px; font-size: 28px; }}
        header p {{ margin: 0; opacity: 0.9; font-size: 15px; }}
        .card {{
            background: var(--card);
            border-radius: 12px;
            padding: 28px;
            margin-bottom: 24px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.06);
            border: 1px solid var(--border);
        }}
        h2 {{
            margin: 0 0 18px;
            font-size: 20px;
            color: #111827;
            border-left: 4px solid var(--primary);
            padding-left: 12px;
        }}
        h3 {{
            margin: 28px 0 12px;
            font-size: 17px;
            color: #374151;
        }}
        p {{ margin: 10px 0; }}
        .muted {{ color: var(--muted); font-size: 14px; }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 14px;
            font-size: 13px;
        }}
        th, td {{
            padding: 10px 8px;
            border: 1px solid var(--border);
            text-align: left;
            vertical-align: top;
        }}
        th {{
            background: #f9fafb;
            font-weight: 600;
            color: #374151;
            white-space: nowrap;
        }}
        tr:nth-child(even) td {{ background: #fafafa; }}
        tr:hover td {{ background: #f0f7ff; }}
        .badge {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            color: #fff;
            white-space: nowrap;
        }}
        .badge-hit {{ background: var(--hit); }}
        .badge-half {{ background: var(--half); color: #422006; }}
        .badge-miss {{ background: var(--miss); }}
        .badge-na {{ background: var(--na); }}
        .score-high {{ color: #047857; font-weight: 700; }}
        .score-mid {{ color: #b45309; font-weight: 700; }}
        .score-low {{ color: #b91c1c; font-weight: 700; }}
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 18px;
            margin-top: 16px;
        }}
        .summary-box {{
            background: #f8fafc;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 18px;
            text-align: center;
        }}
        .summary-box .value {{
            font-size: 28px;
            font-weight: 800;
            color: var(--primary);
            margin: 6px 0;
        }}
        .summary-box .label {{
            font-size: 13px;
            color: var(--muted);
        }}
        .warning {{
            background: var(--warning-bg);
            border: 1px solid var(--warning-border);
            border-radius: 10px;
            padding: 18px;
            margin-top: 18px;
        }}
        .warning strong {{ color: #92400e; }}
        code {{
            background: #f3f4f6;
            padding: 2px 6px;
            border-radius: 4px;
            font-family: "SFMono-Regular", Consolas, monospace;
            font-size: 13px;
        }}
        .two-col {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 24px;
        }}
        @media (max-width: 900px) {{
            .two-col {{ grid-template-columns: 1fr; }}
            th, td {{ padding: 10px 8px; font-size: 13px; }}
        }}
        .section-note {{
            background: #eff6ff;
            border-left: 4px solid var(--primary);
            padding: 14px 16px;
            border-radius: 6px;
            margin: 16px 0;
            font-size: 14px;
        }}
        footer {{
            text-align: center;
            color: var(--muted);
            font-size: 13px;
            margin-top: 40px;
            padding-bottom: 24px;
        }}
    </style>
</head>
<body>
<div class="container">
    <header>
        <h1>奇门遁甲月度指数预测报告</h1>
        <p>{symbol_title} · 2025-01 至 2026-07 回测 · 2026-08 至 2027-12 预测 · 阈值 ±{threshold}% · {flag_str}</p>
    </header>

    <div class="card">
        <h2>用神说明</h2>
        <p>本报告按时家奇门转盘法起盘，投资场景下的基本用神映射如下：</p>
        <table>
            <tr><th>符号</th><th>代表</th><th>本报告含义</th></tr>
            <tr><td><strong>甲（遁于日干）</strong></td><td>求测者 / 投资者 / 资金方</td><td>日干宫状态反映投资者能量与情绪</td></tr>
            <tr><td><strong>时干</strong></td><td>所测之事 / 标的物</td><td>时干宫即用神宫，直接对应科创50 / 创业板指当月走势</td></tr>
            <tr><td><strong>本位宫</strong></td><td>指数固有属性</td><td>科创50 / 创业板五行属火，固定落于<strong>离九宫</strong>，作为五行联动基准</td></tr>
            <tr><td><strong>值符</strong></td><td>大趋势 / 主力 / 政策</td><td>值符宫对用神宫的生克影响全局方向</td></tr>
        </table>
        <p class="muted">主信号来自时干宫（用神宫），日干宫与值符宫提供辅助修正。报告仅作风险偏好参考，不可单独交易。</p>
    </div>

    <div class="card">
        <h2>测试策略与输出规范</h2>
        <ul>
            <li>方向只能用：<strong>涨 / 跌 / 横盘（方向不明）</strong>。</li>
            <li>必须给出 <strong>0-10 评分 + rating_label</strong>。</li>
            <li>必须给出 <strong>大致月度涨跌幅区间</strong>。</li>
            <li>必须附 1-2 句关键信号。</li>
        </ul>
        <h3>rating_label → 幅度区间参考</h3>
        <table>
            <tr><th>rating_label</th><th>0-10 分</th><th>经验幅度区间</th><th>含义</th></tr>
            <tr><td>强机会</td><td>9-10</td><td>+3% ~ +6% 或更高</td><td>月度明显偏强</td></tr>
            <tr><td>机会</td><td>7-8</td><td>+1% ~ +3%</td><td>偏强但受压制</td></tr>
            <tr><td>偏多</td><td>6</td><td>0% ~ +2%</td><td>小幅上涨或持平</td></tr>
            <tr><td>偏多震荡</td><td>5-6</td><td>-1% ~ +2%</td><td>方向不明略偏多</td></tr>
            <tr><td>中性震荡</td><td>5</td><td>-1.5% ~ +1.5%</td><td>无明显方向</td></tr>
            <tr><td>偏空震荡</td><td>5</td><td>-2% ~ 0%</td><td>方向不明略偏空</td></tr>
            <tr><td>偏空</td><td>5</td><td>-2% ~ -1%</td><td>小幅下跌</td></tr>
            <tr><td>高风险</td><td>3-4</td><td>-3% ~ -6%</td><td>月度明显偏弱</td></tr>
            <tr><td>强风险</td><td>1-2</td><td>-4% 以下</td><td>极强偏空</td></tr>
        </table>
        <p class="muted">注：幅度为历史经验区间，仅作风险偏好参考。</p>
    </div>

    <div class="card">
        <h2>命中率汇总</h2>
        <div class="summary-grid">
            <div class="summary-box">
                <div class="label">合计 综合命中率</div>
                <div class="value">{hr*100:.1f}%</div>
                <div class="label">方向 {da*100:.1f}% (n={da_n})</div>
            </div>
            {summary_boxes}
        </div>
        <table>
            <tr><th>指数</th><th>综合命中率</th><th>方向准确率</th><th>HIT</th><th>HALF</th><th>MISS</th></tr>
            <tr><td><strong>合计</strong></td><td><strong>{hr*100:.1f}%</strong></td><td><strong>{da*100:.1f}%</strong></td><td><strong>{total_hit}</strong></td><td><strong>{total_half}</strong></td><td><strong>{total_miss}</strong></td></tr>
            {detail_summary_rows}
        </table>
    </div>

    {detail_sections}

    {forecast_sections}

    {next3_months_section}

    <div class="card">
        <h2>主要问题分析</h2>
        <table>
            <tr><th>问题</th><th>说明</th></tr>
            <tr><td>假多（预测涨实际跌）</td><td>{analysis['false_bull']} 次</td></tr>
            <tr><td>假空（预测跌实际涨）</td><td>{analysis['false_bear']} 次</td></tr>
            <tr><td>横盘误判为方向</td><td>{analysis['false_sideways']} 次</td></tr>
            <tr><td>方向误判为横盘</td><td>{analysis['missed_direction']} 次</td></tr>
        </table>
        <h3>分用神宫五行命中率</h3>
        <table>
            <tr><th>用神宫五行</th><th>综合命中率</th><th>HIT</th><th>HALF</th><th>MISS</th></tr>
            {elem_rows}
        </table>
    </div>

    <div class="card">
        <h2>校验提醒</h2>
        <div class="warning">
            <strong>重要声明：</strong>以上术数输出仅作<strong>风险偏好参考</strong>，不可单独交易。
        </div>
        <ul>
            {special_notes}
            <li>模型命中率不满足交易信号标准，请勿直接用于仓位决策。</li>
        </ul>
    </div>

    <footer>
        {version_info}<br>
        报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')} · 数据来源：data/index_monthly_prices.json / data/us_tech_monthly_prices.json · 生成脚本：scripts/generate_qimen_html_report.py
    </footer>
</div>
</body>
</html>"""
    return html


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=None,
                        help="传统单 JSON 输入（兼容旧接口）")
    parser.add_argument("--sh-input", default=None,
                        help="上证环境评分 JSON")
    parser.add_argument("--kc50-input", default=None,
                        help="科创50三层校验 JSON")
    parser.add_argument("--output", default=None,
                        help="输出 HTML 文件路径")
    args = parser.parse_args()

    if args.sh_input and args.kc50_input:
        with open(args.sh_input, "r", encoding="utf-8") as f:
            sh_data = json.load(f)
        with open(args.kc50_input, "r", encoding="utf-8") as f:
            kc50_data = json.load(f)
        html = build_layer3_html(sh_data, kc50_data)
        out_path = Path(args.output) if args.output else Path("docs/qimen_monthly_backtest_kc50_v2_{}.html".format(datetime.now().strftime("%Y%m%d")))
    elif args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            data = json.load(f)
        html = build_legacy_html(data)
        out_path = Path(args.output) if args.output else Path(args.input.replace("data/", "docs/").replace(".json", ".html"))
    else:
        print("错误：请提供 --input 或同时提供 --sh-input 与 --kc50-input")
        raise SystemExit(1)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"HTML 报告已生成: {out_path}")


if __name__ == "__main__":
    main()
