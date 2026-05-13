#!/usr/bin/env python3
"""打分模块 — 纯计算，无网络，无文件 I/O，从 stocks_config 读取权重配置"""
import sys
sys.path.insert(0, "D:/project")
from stocks_config import SCORE_WEIGHTS


def _score_peg(peg, w):
    if peg is None:
        return 0.0
    t = w["peg"]["thresholds"]
    m = w["peg"]["max"]
    if peg < t[0]: return m
    if peg < t[1]: return round(m * 2 / 3, 4)
    if peg < t[2]: return round(m * 1 / 3, 4)
    return 0.0


def _score_rev_growth(g, w):
    if g is None:
        return 0.0
    t = w["rev_growth"]["thresholds"]
    m = w["rev_growth"]["max"]
    if g > t[0]: return m
    if g > t[1]: return round(m * 0.75, 4)
    if g > t[2]: return round(m * 0.50, 4)
    if g > 0:    return round(m * 0.25, 4)
    return 0.0


def _score_gross_margin(gm, w):
    """返回 (score, warnings)"""
    if gm is None:
        return 0.0, []
    t = w["gross_margin"]["thresholds"]
    m = w["gross_margin"]["max"]
    warnings = []
    if gm > t[0]: return m, warnings
    if gm > t[1]: return round(m * 0.75, 4), warnings
    if gm > t[2]: return round(m * 0.50, 4), warnings
    warnings.append(f"低毛利{gm*100:.1f}%（投资早期/来料加工型，需确认赛道逻辑）")
    return 0.0, warnings


def _score_profit_quality(rev_g, profit_g, w):
    if rev_g is None or profit_g is None:
        return 0.0
    m = w["profit_quality"]["max"]
    diff = profit_g - rev_g
    if diff > 0:      return m
    if diff > -0.05:  return round(m * 0.5, 4)
    return 0.0


def _score_price_position(from_high, w):
    if from_high is None:
        return 0.0
    t = w["price_position"]["thresholds"]
    m = w["price_position"]["max"]
    if from_high < t[0]: return m
    if from_high < t[1]: return round(m * 0.7, 4)
    if from_high < t[2]: return round(m * 0.4, 4)
    return 0.0


def _build_warnings(stock):
    """收集所有需要在输出中显示的警告"""
    warnings = list(stock.get("warnings") or [])
    gm = stock.get("gross_margin")
    if gm is not None and gm < 0.15 and not any("低毛利" in w for w in warnings):
        warnings.append(f"低毛利{gm*100:.1f}%（投资早期/来料加工型，需确认赛道逻辑）")
    rev_g = stock.get("rev_growth_yoy")
    if rev_g is not None and rev_g < 0:
        warnings.append("营收负增长")
    profit_g = stock.get("profit_growth_yoy")
    if profit_g is not None and profit_g < 0:
        warnings.append("亏损阶段（确认是否为投入期）")
    return warnings


def compute_peg_upside(price, peg):
    """PEG=1 公允价相对当前价的涨跌幅，公式：1/peg - 1"""
    if peg is None or peg <= 0 or price is None:
        return None
    return round(1.0 / peg - 1.0, 4)


def grade(score):
    if score >= 8.0: return "蓝-低洼"
    if score >= 6.0: return "绿-合理"
    if score >= 4.0: return "黄-观察"
    return "红-规避"


def score_stock(stock: dict, weights: dict = None) -> dict:
    """
    计算单只股票综合分。
    stock: StockData dict（来自 _fetch_us.py 或 _fetch_a.py 的输出）
    weights: 默认从 stocks_config.SCORE_WEIGHTS 读取，可覆盖（测试用）
    返回: {"score": float, "grade": str, "warnings": list, "peg_upside_pct": float|None}
    """
    w = weights if weights is not None else SCORE_WEIGHTS

    s = 0.0
    s += _score_peg(stock.get("peg"), w)
    s += _score_rev_growth(stock.get("rev_growth_yoy"), w)
    gm_score, gm_warnings = _score_gross_margin(stock.get("gross_margin"), w)
    s += gm_score
    s += _score_profit_quality(stock.get("rev_growth_yoy"), stock.get("profit_growth_yoy"), w)
    s += _score_price_position(stock.get("from_52w_high_pct"), w)

    if stock.get("capex_trend") == "increasing":
        s += w.get("capex_bonus", 0.5)
    if stock.get("insider_signal") == "buying":
        s += w.get("insider_bonus", 0.5)

    all_warnings = _build_warnings(stock) + [ww for ww in gm_warnings
                                              if ww not in _build_warnings(stock)]
    seen = set()
    deduped = []
    for ww in all_warnings:
        if ww not in seen:
            seen.add(ww)
            deduped.append(ww)

    return {
        "score": round(s, 2),
        "grade": grade(round(s, 2)),
        "warnings": deduped,
        "peg_upside_pct": compute_peg_upside(stock.get("price"), stock.get("peg")),
    }
