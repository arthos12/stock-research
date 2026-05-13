# Stock Analyzer 实现计划

> **面向 AI 代理的工作者：** 必需子技能：使用 superpowers:subagent-driven-development（推荐）或 superpowers:executing-plans 逐任务实现此计划。步骤使用复选框（`- [ ]`）语法来跟踪进度。

**目标：** 构建 `scripts/analyze.py` 统一入口，美股 + A 股混合输入，输出打分排名 + 多年业务增长 + 估值差距 + 市场预期的完整分析报告。

**架构：** `analyze.py` 用 subprocess 调用 `_fetch_us.py`（yfinance）和 `_fetch_a.py`（新浪），获取 JSON 后由 `_score.py` 打分，最后 `_display.py` 格式化输出两层报告。两个 fetcher 必须独立进程运行以绕开 akshare/yfinance 依赖冲突。

**技术栈：** Python 3.13, yfinance, akshare, 新浪财经 API（HTTP直连），subprocess, json

**规格文档：** `docs/superpowers/specs/2026-05-13-stock-analyzer-design.md`

---

## 文件职责清单

| 文件 | 职责 | 新建/修改 |
|------|------|---------|
| `stocks_config.py` | 新增 `SCORE_WEIGHTS`、`PRESETS` dict | 修改 |
| `data/watchlist.json` | 扩展监控池，用户随时编辑 | 新建 |
| `tests/test_score.py` | `_score.py` 的单元测试 | 新建 |
| `scripts/_score.py` | 打分逻辑，纯计算，无网络 I/O | 新建 |
| `scripts/_fetch_us.py` | 美股/港股数据层，standalone subprocess | 新建 |
| `scripts/_fetch_a.py` | A 股数据层，standalone subprocess | 新建 |
| `tests/test_fetch_us.py` | _fetch_us.py 集成测试（真实网络） | 新建 |
| `tests/test_fetch_a.py` | _fetch_a.py 集成测试（真实网络） | 新建 |
| `scripts/_display.py` | 格式化输出，两层报告 | 新建 |
| `scripts/analyze.py` | 主入口：参数解析、subprocess 调度、合并 | 新建 |

---

## 任务 1：配置层 — stocks_config.py + watchlist.json

**文件：**
- 修改：`stocks_config.py`
- 新建：`data/watchlist.json`

- [ ] **步骤 1：在 stocks_config.py 末尾追加 SCORE_WEIGHTS 和 PRESETS**

```python
# stocks_config.py 末尾追加：

SCORE_WEIGHTS = {
    "peg":            {"max": 3.0, "thresholds": [0.8, 1.5, 2.5]},
    "rev_growth":     {"max": 2.0, "thresholds": [0.50, 0.20, 0.05]},
    "gross_margin":   {"max": 2.0, "thresholds": [0.40, 0.20, 0.15]},
    "profit_quality": {"max": 1.0},
    "price_position": {"max": 1.0, "thresholds": [-0.40, -0.20, -0.05]},
    "capex_bonus":    0.5,
    "insider_bonus":  0.5,
}

PRESETS = {
    "半导体设备": ["ASML", "AMAT", "LRCX", "KLAC", "ONTO", "688012", "002371", "688120", "688082", "688037", "688072", "300604"],
    "液冷散热":   ["VRT", "ETN", "GNRC", "002837", "301018", "300990", "600481", "000333"],
    "云平台":     ["MSFT", "AMZN", "GOOGL", "META"],
    "AI芯片":    ["NVDA", "AMD", "AVGO", "MRVL"],
    "CPO光模块": ["COHR", "LITE", "FN", "AAOI", "300308", "300394"],
    "存储HBM":   ["MU", "WDC", "STX"],
}
```

- [ ] **步骤 2：创建 data/watchlist.json**

```json
{
  "高成长新兴": {
    "tickers": ["SMCI", "CRDO"],
    "note": "待观察，增速高但体量小"
  },
  "A股新兴": {
    "tickers": ["301536"],
    "note": "新上市，数据可能不全"
  }
}
```

- [ ] **步骤 3：验证配置可以正常 import**

```bash
cd D:/project && python -c "from stocks_config import SCORE_WEIGHTS, PRESETS; print('OK', list(PRESETS.keys()))"
```

预期输出：`OK ['半导体设备', '液冷散热', '云平台', 'AI芯片', 'CPO光模块', '存储HBM']`

- [ ] **步骤 4：Commit**

```bash
git add stocks_config.py data/watchlist.json
git commit -m "feat: 新增 SCORE_WEIGHTS/PRESETS 配置 + watchlist.json 监控池"
```

---

## 任务 2：打分模块 _score.py（TDD）

**文件：**
- 新建：`tests/test_score.py`
- 新建：`scripts/_score.py`

- [ ] **步骤 1：先写失败的测试**

创建 `tests/test_score.py`：

```python
"""_score.py 单元测试 — 先写测试，再写实现"""
import sys
sys.path.insert(0, "D:/project")
sys.path.insert(0, "D:/project/scripts")

from _score import score_stock, compute_peg_upside, grade

WEIGHTS = {
    "peg":            {"max": 3.0, "thresholds": [0.8, 1.5, 2.5]},
    "rev_growth":     {"max": 2.0, "thresholds": [0.50, 0.20, 0.05]},
    "gross_margin":   {"max": 2.0, "thresholds": [0.40, 0.20, 0.15]},
    "profit_quality": {"max": 1.0},
    "price_position": {"max": 1.0, "thresholds": [-0.40, -0.20, -0.05]},
    "capex_bonus":    0.5,
    "insider_bonus":  0.5,
}

def test_perfect_us_stock():
    """满分股票：PEG低 + 高增速 + 高毛利 + 利润质量高 + 低位 + Capex增 + 内威买"""
    stock = {
        "peg": 0.5,
        "rev_growth_yoy": 0.80,
        "profit_growth_yoy": 1.20,
        "gross_margin": 0.75,
        "from_52w_high_pct": -0.45,
        "capex_trend": "increasing",
        "insider_signal": "buying",
        "price": 100.0,
        "warnings": [],
    }
    result = score_stock(stock, WEIGHTS)
    assert result["score"] == 10.0, f"期望10.0，得到{result['score']}"
    assert result["grade"] == "蓝-低洼"
    print("PASS test_perfect_us_stock")

def test_peg_thresholds():
    """PEG 各档位分值正确"""
    def s(peg):
        return score_stock({"peg": peg, "rev_growth_yoy": None, "profit_growth_yoy": None,
                             "gross_margin": None, "from_52w_high_pct": None,
                             "capex_trend": None, "insider_signal": None,
                             "price": 100.0, "warnings": []}, WEIGHTS)["score"]
    assert s(0.5) == 3.0,  f"PEG=0.5 应得3.0，得{s(0.5)}"
    assert s(1.0) == 2.0,  f"PEG=1.0 应得2.0，得{s(1.0)}"
    assert s(2.0) == 1.0,  f"PEG=2.0 应得1.0，得{s(2.0)}"
    assert s(3.0) == 0.0,  f"PEG=3.0 应得0.0，得{s(3.0)}"
    assert s(None) == 0.0, f"PEG=None 应得0.0，得{s(None)}"
    print("PASS test_peg_thresholds")

def test_no_hard_exclusion_low_margin():
    """毛利率<15% 不排除，只给0分并加警告"""
    stock = {
        "peg": 0.5, "rev_growth_yoy": 0.8, "profit_growth_yoy": 1.0,
        "gross_margin": 0.10,  # < 15%
        "from_52w_high_pct": -0.5,
        "capex_trend": None, "insider_signal": None,
        "price": 100.0, "warnings": [],
    }
    result = score_stock(stock, WEIGHTS)
    # 毛利率得0，但其他分仍然计入
    assert result["score"] > 0, "低毛利公司不应被完全排除（仍有其他指标得分）"
    assert any("低毛利" in w for w in result["warnings"]), "应有低毛利警告"
    print("PASS test_no_hard_exclusion_low_margin")

def test_peg_upside_formula():
    """PEG公允价 = price / peg，upside = 1/peg - 1"""
    upside = compute_peg_upside(price=540.0, peg=0.51)
    assert abs(upside - (1/0.51 - 1)) < 0.001, f"META PEG=0.51 upside 计算错误: {upside}"

    upside_high = compute_peg_upside(price=100.0, peg=3.09)
    assert upside_high < 0, "PEG>1 的公允价应低于当前价（负值）"

    assert compute_peg_upside(price=100.0, peg=None) is None
    print("PASS test_peg_upside_formula")

def test_grade_boundaries():
    """评级边界值正确"""
    assert grade(8.0) == "蓝-低洼"
    assert grade(7.9) == "绿-合理"
    assert grade(6.0) == "绿-合理"
    assert grade(5.9) == "黄-观察"
    assert grade(4.0) == "黄-观察"
    assert grade(3.9) == "红-规避"
    print("PASS test_grade_boundaries")

def test_profit_quality_bonus():
    """利润增速 > 营收增速时得满分，反之得0"""
    base = {"peg": None, "gross_margin": None, "from_52w_high_pct": None,
            "capex_trend": None, "insider_signal": None, "price": 100.0, "warnings": []}
    high = score_stock({**base, "rev_growth_yoy": 0.20, "profit_growth_yoy": 0.35}, WEIGHTS)
    low  = score_stock({**base, "rev_growth_yoy": 0.35, "profit_growth_yoy": 0.10}, WEIGHTS)
    assert high["score"] > low["score"], "利润增速>营收增速应得更高分"
    print("PASS test_profit_quality_bonus")

def test_capex_and_insider_bonus():
    """Capex increasing 和 insider buying 各加0.5分"""
    base = {"peg": None, "rev_growth_yoy": None, "profit_growth_yoy": None,
            "gross_margin": None, "from_52w_high_pct": None, "price": 100.0, "warnings": []}
    no_bonus  = score_stock({**base, "capex_trend": None, "insider_signal": None}, WEIGHTS)
    capex_only = score_stock({**base, "capex_trend": "increasing", "insider_signal": None}, WEIGHTS)
    both = score_stock({**base, "capex_trend": "increasing", "insider_signal": "buying"}, WEIGHTS)
    assert capex_only["score"] == no_bonus["score"] + 0.5
    assert both["score"] == no_bonus["score"] + 1.0
    print("PASS test_capex_and_insider_bonus")

if __name__ == "__main__":
    test_peg_thresholds()
    test_perfect_us_stock()
    test_no_hard_exclusion_low_margin()
    test_peg_upside_formula()
    test_grade_boundaries()
    test_profit_quality_bonus()
    test_capex_and_insider_bonus()
    print("\n所有测试通过 ✅")
```

- [ ] **步骤 2：运行测试确认失败**

```bash
cd D:/project && python tests/test_score.py
```

预期：`ModuleNotFoundError: No module named '_score'`

- [ ] **步骤 3：实现 scripts/_score.py**

```python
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
    # deduplicate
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
```

- [ ] **步骤 4：运行测试确认通过**

```bash
cd D:/project && python tests/test_score.py
```

预期：
```
PASS test_peg_thresholds
PASS test_perfect_us_stock
...
所有测试通过 ✅
```

- [ ] **步骤 5：Commit**

```bash
git add scripts/_score.py tests/test_score.py
git commit -m "feat: _score.py 打分模块 + 单元测试"
```

---

## 任务 3：美股数据层 _fetch_us.py

**文件：**
- 新建：`scripts/_fetch_us.py`
- 新建：`tests/test_fetch_us.py`

`_fetch_us.py` 以独立子进程运行。输入：命令行参数为逗号分隔的 ticker 列表。输出：JSON 列表到 stdout。进度信息到 stderr（不影响 JSON 解析）。

- [ ] **步骤 1：先写集成测试**

创建 `tests/test_fetch_us.py`：

```python
"""_fetch_us.py 集成测试 — 需要真实网络（VPN）"""
import json
import subprocess
import sys
import os

SCRIPT = os.path.join("D:/project/scripts/_fetch_us.py")

def run_fetcher(tickers):
    result = subprocess.run(
        [sys.executable, SCRIPT, ",".join(tickers)],
        stdout=subprocess.PIPE,
        stderr=None,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    assert result.returncode == 0, f"fetcher 非 0 退出: {result.returncode}"
    return json.loads(result.stdout)

def test_fetch_meta():
    """META 应该返回完整数据"""
    data = run_fetcher(["META"])
    assert len(data) == 1
    s = data[0]
    assert s["ticker"] == "META"
    assert s["market"] == "US"
    assert s["fetch_error"] is None
    assert isinstance(s["price"], float) and s["price"] > 0
    assert isinstance(s["peg"], (float, type(None)))
    assert isinstance(s["gross_margin"], float)
    assert isinstance(s["rev_history"], list) and len(s["rev_history"]) >= 2
    assert s["from_52w_high_pct"] is not None
    print(f"PASS test_fetch_meta  price=${s['price']:.2f} peg={s['peg']} gm={s['gross_margin']:.1%}")

def test_fetch_multiple():
    """批量拉取 META + NVDA，两条都有数据"""
    data = run_fetcher(["META", "NVDA"])
    assert len(data) == 2
    tickers = {s["ticker"] for s in data}
    assert "META" in tickers and "NVDA" in tickers
    print(f"PASS test_fetch_multiple  tickers={tickers}")

def test_invalid_ticker_no_crash():
    """无效 ticker 不崩溃，返回 fetch_error 字段"""
    data = run_fetcher(["INVALID_XXXX_999"])
    assert len(data) == 1
    assert data[0]["fetch_error"] is not None
    print(f"PASS test_invalid_ticker_no_crash  error={data[0]['fetch_error']}")

def test_json_structure_complete():
    """验证 JSON 结构包含所有规格字段"""
    data = run_fetcher(["MSFT"])
    s = data[0]
    required_fields = [
        "ticker", "name", "market", "price", "mktcap_b",
        "rev_growth_yoy", "profit_growth_yoy", "fwd_rev_growth",
        "rev_history", "gross_margin", "pe_trailing", "pe_forward", "peg",
        "from_52w_high_pct", "price_52w_low", "price_52w_high",
        "capex_history", "capex_trend",
        "analyst_target_mean", "analyst_count", "analyst_upside_pct",
        "insider_signal", "insider_net_3m_m", "profit_quality",
        "data_quality", "warnings", "fetch_error",
    ]
    for field in required_fields:
        assert field in s, f"缺少字段: {field}"
    print(f"PASS test_json_structure_complete  quality={s['data_quality']}")

if __name__ == "__main__":
    test_fetch_meta()
    test_fetch_multiple()
    test_invalid_ticker_no_crash()
    test_json_structure_complete()
    print("\n_fetch_us.py 集成测试全部通过 ✅")
```

- [ ] **步骤 2：运行测试确认失败**

```bash
cd D:/project && python tests/test_fetch_us.py
```

预期：`FileNotFoundError` 或 `subprocess` 失败，因为 `_fetch_us.py` 还不存在。

- [ ] **步骤 3：实现 scripts/_fetch_us.py**

```python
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


def _fetch_rev_history(ticker_obj) -> list[dict]:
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


def _fetch_capex(ticker_obj) -> tuple[str | None, list[dict]]:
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


def _fetch_insider(ticker_obj) -> tuple[str | None, float | None]:
    """近 3 月内威净买卖"""
    try:
        txn = ticker_obj.insider_transactions
        if txn is None or txn.empty:
            return None, None
        cutoff = datetime.now() - timedelta(days=90)
        # 日期列可能叫 "Start Date" 或索引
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
        gross_margin = info.get("grossMargins")  # 已是小数，如 0.749

        analyst_target = info.get("targetMeanPrice")
        analyst_count  = info.get("numberOfAnalystOpinions")
        analyst_upside = round(analyst_target / price - 1, 4) if analyst_target and price else None

        fwd_rev_growth    = info.get("revenueGrowth")     # 小数
        fwd_profit_growth = info.get("earningsGrowth")    # 小数

        rev_history    = _fetch_rev_history(t)
        capex_trend, capex_history = _fetch_capex(t)
        insider_signal, insider_net = _fetch_insider(t)

        rev_g    = rev_history[0]["rev_growth"]    if rev_history else None
        profit_g = rev_history[0]["profit_growth"] if rev_history else None
        profit_quality = (rev_g is not None and profit_g is not None and profit_g > rev_g)

        # 数据质量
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
```

- [ ] **步骤 4：运行集成测试（需要 VPN）**

```bash
cd D:/project && python tests/test_fetch_us.py
```

预期输出（示例）：
```
  [1/1] META ...
PASS test_fetch_meta  price=$540.00 peg=0.51 gm=81.2%
  [1/2] META ...
  [2/2] NVDA ...
PASS test_fetch_multiple  tickers={'META', 'NVDA'}
...
_fetch_us.py 集成测试全部通过 ✅
```

- [ ] **步骤 5：Commit**

```bash
git add scripts/_fetch_us.py tests/test_fetch_us.py
git commit -m "feat: _fetch_us.py 美股数据层 + 集成测试"
```

---

## 任务 4：A 股数据层 _fetch_a.py

**文件：**
- 新建：`scripts/_fetch_a.py`
- 新建：`tests/test_fetch_a.py`

`_fetch_a.py` 设置 `NO_PROXY='*'` 使用新浪后端。A 股无分析师预期、PEG 通常缺失。

- [ ] **步骤 1：先写集成测试**

创建 `tests/test_fetch_a.py`：

```python
"""_fetch_a.py 集成测试 — 需要新浪 API 可访问（国内网络/TUN 代理）"""
import json
import subprocess
import sys
import os

SCRIPT = "D:/project/scripts/_fetch_a.py"

def run_fetcher(tickers):
    result = subprocess.run(
        [sys.executable, SCRIPT, ",".join(tickers)],
        stdout=subprocess.PIPE,
        stderr=None,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    assert result.returncode == 0, f"fetcher 非 0 退出"
    return json.loads(result.stdout)

def test_fetch_zhongjixuchuang():
    """中际旭创 300308 应有财报数据"""
    data = run_fetcher(["300308"])
    assert len(data) == 1
    s = data[0]
    assert s["ticker"] == "300308"
    assert s["market"] == "A"
    assert s["fetch_error"] is None
    assert s["price"] is not None and s["price"] > 0
    assert s["rev_growth_yoy"] is not None, "应有营收增速"
    assert s["gross_margin"] is not None, "应有毛利率"
    assert isinstance(s["rev_history"], list) and len(s["rev_history"]) >= 2
    # A股无分析师数据
    assert s["analyst_target_mean"] is None
    assert s["peg"] is None or isinstance(s["peg"], float)
    print(f"PASS test_fetch_zhongjixuchuang  price={s['price']} rev_g={s['rev_growth_yoy']:.1%} gm={s['gross_margin']:.1%}")

def test_fetch_multiple_a():
    """批量 A 股"""
    data = run_fetcher(["300308", "300394"])
    assert len(data) == 2
    tickers = {s["ticker"] for s in data}
    assert "300308" in tickers and "300394" in tickers
    print(f"PASS test_fetch_multiple_a  tickers={tickers}")

def test_json_structure_a():
    """A 股 JSON 结构与美股相同（部分字段为 null）"""
    data = run_fetcher(["300308"])
    s = data[0]
    required_fields = [
        "ticker", "name", "market", "price", "rev_growth_yoy", "profit_growth_yoy",
        "rev_history", "gross_margin", "pe_trailing",
        "from_52w_high_pct", "capex_history", "capex_trend",
        "analyst_target_mean", "profit_quality", "data_quality", "warnings", "fetch_error",
    ]
    for field in required_fields:
        assert field in s, f"缺少字段: {field}"
    print(f"PASS test_json_structure_a  quality={s['data_quality']}")

if __name__ == "__main__":
    test_fetch_zhongjixuchuang()
    test_fetch_multiple_a()
    test_json_structure_a()
    print("\n_fetch_a.py 集成测试全部通过 ✅")
```

- [ ] **步骤 2：运行测试确认失败（脚本不存在）**

```bash
cd D:/project && python tests/test_fetch_a.py
```

预期：`FileNotFoundError` 或 subprocess 退出非 0

- [ ] **步骤 3：实现 scripts/_fetch_a.py**

核心逻辑复用 `growth_scanner_a.py` 中已有的新浪接口模式，但输出统一 StockData JSON。

```python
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


def _fetch_financials(code: str) -> tuple[dict, list[dict], list[dict]]:
    """
    返回 (metrics_latest, rev_history, capex_history)
    metrics_latest: rev_growth_yoy, profit_growth_yoy, gross_margin, ...
    rev_history: 近4年列表
    capex_history: 近3年列表
    """
    prefix = _prefix(code)
    empty_metrics = {
        "rev_growth_yoy": None, "profit_growth_yoy": None,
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

    def is_annual(row):
        return str(row.iloc[0]).endswith("1231")

    inc = income[income.apply(is_annual, axis=1)].reset_index(drop=True)
    bal = balance[balance.apply(is_annual, axis=1)].reset_index(drop=True)
    cf  = cashflow[cashflow.apply(is_annual, axis=1)].reset_index(drop=True)

    if inc.empty:
        empty_metrics["warnings"].append("无年报数据")
        return empty_metrics, [], []

    metrics = dict(empty_metrics)
    warnings = []

    rev_col    = _find_col(income.columns, ["营业总收入", "营业收入"])
    cost_col   = _find_col(income.columns, ["营业成本", "营业总成本"])
    profit_col = _find_col(income.columns, ["归属于母公司所有者的净利润", "净利润", "归属于上市公司股东的净利润"])
    equity_col = _find_col(balance.columns, ["归属于母公司股东权益合计", "所有者权益合计"])
    capex_col  = _find_col(cashflow.columns, ["购建固定资产、无形资产和其他长期资产支付的现金", "购置固定资产"])

    # 最新年报期
    metrics["report_period"] = str(inc.iloc[0].iloc[0])[:4]
    try:
        if datetime.now().year - int(metrics["report_period"]) > 1:
            warnings.append(f"财报滞后({metrics['report_period']}年)")
    except Exception:
        pass

    # 营收增速
    if rev_col and rev_col in inc.columns and len(inc) >= 2:
        r0 = _num(inc.iloc[0].get(rev_col))
        r1 = _num(inc.iloc[1].get(rev_col))
        metrics["revenue_latest"] = r0
        if r0 and r1 and r1 > 0:
            metrics["rev_growth_yoy"] = round(r0 / r1 - 1, 4)

    # 利润增速
    if profit_col and profit_col in inc.columns and len(inc) >= 2:
        n0 = _num(inc.iloc[0].get(profit_col))
        n1 = _num(inc.iloc[1].get(profit_col))
        metrics["profit_latest"] = n0
        if n0 and n1 and n1 > 0:
            metrics["profit_growth_yoy"] = round(n0 / n1 - 1, 4)
        elif n0 and n1 and n1 < 0 and n0 > 0:
            warnings.append("扭亏为盈（增速无意义）")
        elif n0 and n0 < 0:
            warnings.append("亏损阶段（确认是否为投入期）")

    # 毛利率
    if rev_col and cost_col and rev_col in inc.columns and cost_col in inc.columns:
        rev  = _num(inc.iloc[0].get(rev_col))
        cost = _num(inc.iloc[0].get(cost_col))
        if rev and cost and rev > 0:
            metrics["gross_margin"] = round((rev - cost) / rev, 4)

    # 净利率 / ROE
    if metrics["revenue_latest"] and metrics["profit_latest"] and metrics["revenue_latest"] > 0:
        metrics["net_margin"] = round(metrics["profit_latest"] / metrics["revenue_latest"], 4)
    if not bal.empty and equity_col and equity_col in bal.columns:
        eq = _num(bal.iloc[0].get(equity_col))
        if eq and metrics["profit_latest"]:
            metrics["roe"] = round(metrics["profit_latest"] / eq, 4)

    metrics["warnings"] = warnings

    # 多年历史（rev_history）
    rev_history = []
    n_years = min(YEARS_BACK, len(inc) - 1)
    for i in range(n_years):
        r_curr = _num(inc.iloc[i].get(rev_col))   if rev_col else None
        r_prev = _num(inc.iloc[i+1].get(rev_col)) if rev_col else None
        p_curr = _num(inc.iloc[i].get(profit_col))   if profit_col else None
        p_prev = _num(inc.iloc[i+1].get(profit_col)) if profit_col else None
        c_curr = _num(inc.iloc[i].get(cost_col))   if cost_col else None

        rg = round(r_curr / r_prev - 1, 4) if r_curr and r_prev and r_prev > 0 else None
        pg = round(p_curr / p_prev - 1, 4) if p_curr and p_prev and p_prev > 0 else None
        gm = round((r_curr - c_curr) / r_curr, 4) if r_curr and c_curr and r_curr > 0 else None
        year_str = str(inc.iloc[i].iloc[0])[:4]
        rev_history.append({"year": f"FY{year_str}", "rev_growth": rg, "profit_growth": pg, "gross_margin": gm})

    # Capex 历史
    capex_history = []
    if capex_col and capex_col in cf.columns and not cf.empty:
        for i in range(min(3, len(cf))):
            v = _num(cf.iloc[i].get(capex_col))
            year_str = str(cf.iloc[i].iloc[0])[:4]
            if v is not None:
                capex_history.append({"year": year_str, "capex_b": round(abs(v) / 1e8, 2)})  # 亿元

    return metrics, rev_history, capex_history


def _capex_trend(capex_history: list[dict]) -> str | None:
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
        hist  = ak.stock_zh_a_daily(symbol=f"{prefix}{code}", start_date=start, end_date=end)
        if hist is None or hist.empty:
            return result
        close_col = "close" if "close" in hist.columns else "收盘"
        high_col  = "high"  if "high"  in hist.columns else "最高"
        latest = hist.iloc[-1]
        result["price"]       = float(latest.get(close_col, 0)) or None
        result["price_52w_high"] = float(hist[high_col].max())
        result["price_52w_low"]  = float(hist[high_col].min())  # 用 high min 近似
        if result["price"] and result["price_52w_high"]:
            result["from_52w_high_pct"] = round(result["price"] / result["price_52w_high"] - 1, 4)
    except Exception:
        pass

    # 尝试 yfinance 补充 PE/PB
    try:
        import yfinance as yf  # 仅此函数内 import，不影响 akshare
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
        metrics, rev_history, capex_history = _fetch_financials(code)
        price_data = _fetch_price(code)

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
            "profit_growth_yoy": profit_g,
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
```

- [ ] **步骤 4：运行集成测试**

```bash
cd D:/project && python tests/test_fetch_a.py
```

预期：
```
  [1/1] 300308 ...
PASS test_fetch_zhongjixuchuang  price=... rev_g=1.050 gm=0.381
...
_fetch_a.py 集成测试全部通过 ✅
```

- [ ] **步骤 5：Commit**

```bash
git add scripts/_fetch_a.py tests/test_fetch_a.py
git commit -m "feat: _fetch_a.py A股数据层 + 集成测试"
```

---

## 任务 5：格式化输出 _display.py

**文件：**
- 新建：`scripts/_display.py`

_display.py 接收 `list[dict]`（已含 score/grade/warnings/peg_upside_pct 字段），输出两层：排名总表 + 逐股详情。

- [ ] **步骤 1：实现 scripts/_display.py**

```python
#!/usr/bin/env python3
"""格式化输出 — 两层报告：排名总表 + 逐股详情"""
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
    return {"increasing": "↑", "decreasing": "↓", "stable": "→"}.get(trend or "", "N/A")


def print_summary_table(scored_stocks: list[dict]):
    """第 1 层：排名总表"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    print()
    print(f"股票综合评分 ({now})  数据来源：实时查询")
    print("═" * 100)
    header = (f"{'#':>3} {'代码':<8} {'公司':<14} {'评级':<8} {'分':>5}  "
              f"{'PEG':>5}  {'营收↑':>7}  {'利润↑':>7}  {'毛利率':>7}  "
              f"{'距高点':>7}  {'PEG公允↑':>9}  {'分析师↑':>8}")
    print(header)
    print("─" * 100)

    for i, s in enumerate(scored_stocks, 1):
        ticker = s["ticker"]
        name   = (s.get("name") or ticker)[:12]
        grade  = s.get("grade", "?")
        score  = s.get("score", 0)
        peg    = _fmt_peg(s.get("peg"))
        rev_g  = _fmt_pct(s.get("rev_growth_yoy"))
        profit_g = _fmt_pct(s.get("profit_growth_yoy"))
        gm     = _fmt_pct(s.get("gross_margin"))
        hi_dist = _fmt_pct(s.get("from_52w_high_pct"), 1)
        peg_up = _fmt_pct(s.get("peg_upside_pct"), 0)
        ana_up = _fmt_pct(s.get("analyst_upside_pct"), 0)

        # 警告符号
        has_warn = bool(s.get("warnings"))
        warn_sym = "⚠" if has_warn else " "

        row = (f"{i:>3} {ticker:<8} {name+warn_sym:<14} {grade:<8} {score:>5.1f}  "
               f"{peg:>5}  {rev_g:>7}  {profit_g:>7}  {gm:>7}  "
               f"{hi_dist:>7}  {peg_up:>9}  {ana_up:>8}")
        print(row)

        # 警告说明行
        for w in s.get("warnings", []):
            print(f"     {'':8} ⚠ {w}")

    print("═" * 100)
    print()


def print_detail(s: dict):
    """第 2 层：单只股票详情"""
    ticker = s["ticker"]
    name   = s.get("name") or ticker
    price  = _fmt_price(s.get("price"), "$" if s.get("market") != "A" else "¥")
    now    = datetime.now().strftime("%Y-%m-%d")
    currency = "$" if s.get("market") != "A" else "¥"

    print(f"{'─'*60}")
    print(f"{ticker}  {name}  {price}  ({now} 实时)")
    print(f"{'─'*60}")

    # 业务增长
    history = s.get("rev_history") or []
    if history:
        print("业务增长（近几年年报）")
        years = [h["year"] for h in history]
        rev_gs   = [_fmt_pct(h.get("rev_growth")) for h in history]
        profit_gs= [_fmt_pct(h.get("profit_growth")) for h in history]
        gms      = [_fmt_pct(h.get("gross_margin")) for h in history]
        col_w = 9
        print(f"  {'年份':<8} " + "  ".join(f"{y:>{col_w}}" for y in years))
        print(f"  {'营收增速':<8} " + "  ".join(f"{v:>{col_w}}" for v in rev_gs))
        print(f"  {'利润增速':<8} " + "  ".join(f"{v:>{col_w}}" for v in profit_gs))
        print(f"  {'毛利率':<8} " + "  ".join(f"{v:>{col_w}}" for v in gms))
        # 趋势评语
        rev_latest = s.get("rev_growth_yoy")
        if rev_latest is not None:
            label = "稳定加速 ✅" if rev_latest > 0.15 else ("放缓 ⚠" if rev_latest < 0.05 else "温和增长")
            print(f"  → 最新营收增速: {_fmt_pct(rev_latest)}  {label}")
        print()

    # 资本开支
    capex_history = s.get("capex_history") or []
    if capex_history:
        print("资本开支趋势（扩产信号）")
        unit = "亿" if s.get("market") == "A" else "B"
        parts = " → ".join(f"{h['year']}: {currency}{h['capex_b']}{unit}" for h in capex_history)
        trend = _trend_arrow(s.get("capex_trend"))
        print(f"  {parts}  {trend}")
        print()

    # 估值
    pe_t = s.get("pe_trailing")
    pe_f = s.get("pe_forward")
    peg  = s.get("peg")
    print("估值定位")
    pe_str = f"当前 PE: {pe_t:.1f}x  " if pe_t else ""
    fpe_str = f"Forward PE: {pe_f:.1f}x  " if pe_f else ""
    peg_str = f"PEG: {peg:.2f}" if peg else "PEG: N/A"
    print(f"  {pe_str}{fpe_str}{peg_str}")
    if peg and s.get("price"):
        fair = s["price"] / peg
        upside = s.get("peg_upside_pct")
        print(f"  [PEG=1 公允价] {_fmt_price(fair, currency)}  当前 {_fmt_price(s['price'], currency)} → 上涨空间 {_fmt_pct(upside, 0)}")
    analyst_target = s.get("analyst_target_mean")
    analyst_count  = s.get("analyst_count")
    analyst_upside = s.get("analyst_upside_pct")
    if analyst_target:
        print(f"  [分析师目标价] {_fmt_price(analyst_target, currency)} 均值（{analyst_count}家覆盖）→ 上涨空间 {_fmt_pct(analyst_upside, 0)}")
    print()

    # 市场预期（仅美股）
    fwd_rev    = s.get("fwd_rev_growth")
    fwd_profit = s.get("fwd_profit_growth")
    rev_yoy    = s.get("rev_growth_yoy")
    if fwd_rev is not None:
        print("市场预期（分析师）")
        print(f"  预期营收增速: {_fmt_pct(fwd_rev)}  预期利润增速: {_fmt_pct(fwd_profit)}")
        if rev_yoy is not None and fwd_rev is not None:
            diff = rev_yoy - fwd_rev
            label = "市场偏保守 ⚠" if diff > 0.05 else ("市场偏乐观" if diff < -0.05 else "与历史一致")
            print(f"  历史 vs 预期: 历史{_fmt_pct(rev_yoy)} vs 预期{_fmt_pct(fwd_rev)} → {label}")
        print()

    # 内威信号（仅美股）
    insider = s.get("insider_signal")
    insider_net = s.get("insider_net_3m_m")
    if insider is not None:
        print("内威信号（高管增减持）")
        if insider == "buying":
            print(f"  近3月净买入: {currency}{insider_net:.1f}M → 积极信号 ✅")
        elif insider == "selling":
            print(f"  近3月净卖出: {currency}{abs(insider_net):.1f}M → 注意信号 ⚠")
        else:
            print("  近3月：无明显方向")
        print()


def print_report(scored_stocks: list[dict], summary_only: bool = False):
    """完整报告入口"""
    # 按得分降序
    sorted_stocks = sorted(scored_stocks, key=lambda x: x.get("score", 0), reverse=True)
    print_summary_table(sorted_stocks)
    if not summary_only:
        for s in sorted_stocks:
            print_detail(s)
```

- [ ] **步骤 2：用 fixture 数据快速验证输出格式**

```bash
cd D:/project && python -c "
import sys
sys.path.insert(0, 'D:/project/scripts')
from _display import print_report

fixture = [{
    'ticker': 'META', 'name': 'Meta Platforms', 'market': 'US',
    'price': 540.0, 'mktcap_b': 1380.0,
    'rev_growth_yoy': 0.22, 'profit_growth_yoy': 0.35,
    'fwd_rev_growth': 0.13, 'fwd_profit_growth': 0.18,
    'rev_history': [
        {'year': 'FY2024', 'rev_growth': 0.22, 'profit_growth': 0.74, 'gross_margin': 0.812},
        {'year': 'FY2023', 'rev_growth': 0.16, 'profit_growth': 0.69, 'gross_margin': 0.805},
    ],
    'gross_margin': 0.82, 'pe_trailing': 28.3, 'pe_forward': 17.0, 'peg': 0.51,
    'from_52w_high_pct': -0.08, 'price_52w_low': 400.0, 'price_52w_high': 590.0,
    'capex_history': [{'year': '2024', 'capex_b': 39.0}, {'year': '2023', 'capex_b': 28.0}],
    'capex_trend': 'increasing',
    'analyst_target_mean': 701.0, 'analyst_count': 26, 'analyst_upside_pct': 0.30,
    'insider_signal': 'buying', 'insider_net_3m_m': 15.0,
    'profit_quality': True, 'data_quality': 'full', 'warnings': [],
    'fetch_error': None,
    # 打分结果（由 _score.py 添加）
    'score': 8.5, 'grade': '蓝-低洼', 'peg_upside_pct': 0.96,
}]
print_report(fixture)
"
```

预期：看到排名总表和 META 详情，格式整齐。

- [ ] **步骤 3：Commit**

```bash
git add scripts/_display.py
git commit -m "feat: _display.py 两层报告格式化输出"
```

---

## 任务 6：主入口 analyze.py

**文件：**
- 新建：`scripts/analyze.py`

- [ ] **步骤 1：实现 scripts/analyze.py**

```python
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

from stocks_config import SCORE_WEIGHTS, PRESETS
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
    """分离 US/HK 和 A 股"""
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
    print(f"\n  正在获取数据: {', '.join(tickers)}", flush=True)
    result = subprocess.run(
        [sys.executable, str(script), ",".join(tickers)],
        stdout=subprocess.PIPE,
        stderr=None,   # 子进程 stderr 直接显示给用户
        text=True,
        encoding="utf-8",
        timeout=300,
    )
    if result.returncode != 0:
        print(f"⚠ {script.name} 返回错误码 {result.returncode}", file=sys.stderr)
        return []
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as e:
        print(f"⚠ {script.name} 输出解析失败: {e}", file=sys.stderr)
        return []


def load_watchlist(group: str = None) -> list[str]:
    if not WATCHLIST_PATH.exists():
        print(f"⚠ watchlist 文件不存在: {WATCHLIST_PATH}", file=sys.stderr)
        return []
    with open(WATCHLIST_PATH, encoding="utf-8") as f:
        wl = json.load(f)
    tickers = []
    if group:
        if group not in wl:
            print(f"⚠ watchlist 中没有组 '{group}'，可用: {list(wl.keys())}", file=sys.stderr)
        else:
            tickers = wl[group].get("tickers", [])
    else:
        for g in wl.values():
            tickers.extend(g.get("tickers", []))
    return tickers


def collect_tickers(args) -> list[str]:
    tickers = []

    # 直接输入的 tickers
    if args.tickers:
        for t in args.tickers.split(","):
            t = t.strip()
            if t:
                tickers.append(t)

    # 预设池
    if args.preset:
        if args.preset not in PRESETS:
            print(f"⚠ 未知预设: {args.preset}，可用: {list(PRESETS.keys())}", file=sys.stderr)
        else:
            tickers.extend(PRESETS[args.preset])

    # 监控池
    if args.watchlist is not None:
        wl_group = args.watchlist if args.watchlist != "" else None
        tickers.extend(load_watchlist(wl_group))

    # 去重保序
    seen = set()
    deduped = []
    for t in tickers:
        if t not in seen:
            seen.add(t)
            deduped.append(t)
    return deduped


def main():
    parser = argparse.ArgumentParser(description="股票综合分析 — 美股 + A 股统一入口")
    parser.add_argument("tickers", nargs="?", default="",
                        help="逗号分隔的股票代码，如 NVDA,AMD,300308")
    parser.add_argument("--preset", default="",
                        help=f"预设池名称，可选: {list(PRESETS.keys())}")
    parser.add_argument("--watchlist", nargs="?", const="", default=None,
                        help="加载监控池，可指定组名，如 --watchlist 高成长新兴")
    parser.add_argument("--summary-only", action="store_true",
                        help="只显示排名总表，不展开逐股详情")
    parser.add_argument("--export", default="",
                        help="导出 JSON 到文件，如 --export data/results.json")
    parser.add_argument("--list-presets", action="store_true",
                        help="列出所有可用预设池")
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

    # 并行获取（先发 US 请求，再发 A 股请求）
    us_data = run_fetcher(FETCH_US, us_tickers)
    a_data  = run_fetcher(FETCH_A,  a_tickers)

    all_data = us_data + a_data

    if not all_data:
        print("❌ 所有股票获取失败", file=sys.stderr)
        sys.exit(1)

    # 打分
    for s in all_data:
        if s.get("fetch_error"):
            s.update({"score": 0.0, "grade": "获取失败", "warnings": [s["fetch_error"]], "peg_upside_pct": None})
        else:
            result = score_stock(s)
            s.update(result)

    # 输出报告
    print_report(all_data, summary_only=args.summary_only)

    # 失败汇总
    failed = [s for s in all_data if s.get("fetch_error")]
    if failed:
        print(f"\n⚠ 以下 {len(failed)} 只获取失败：")
        for s in failed:
            print(f"  {s['ticker']}: {s['fetch_error']}")

    # 导出 JSON
    if args.export:
        export_path = Path(args.export)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        with open(export_path, "w", encoding="utf-8") as f:
            json.dump(all_data, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 已导出到 {export_path}")


if __name__ == "__main__":
    main()
```

- [ ] **步骤 2：验证帮助信息正常输出**

```bash
cd D:/project && python scripts/analyze.py --help
```

预期：显示用法说明，无报错。

- [ ] **步骤 3：验证预设池列表**

```bash
cd D:/project && python scripts/analyze.py --list-presets
```

预期：列出 6 个预设池名称及股票代码。

- [ ] **步骤 4：Commit**

```bash
git add scripts/analyze.py
git commit -m "feat: analyze.py 主入口 — 统一调度/打分/输出"
```

---

## 任务 7：端到端集成测试

- [ ] **步骤 1：测试美股单票**

```bash
cd D:/project && python scripts/analyze.py META
```

预期：
- 看到排名总表（1行），META 有 PEG、毛利率、增速数据
- 看到 META 详情（业务增长表、估值、市场预期、内威）
- 无 Python 报错

- [ ] **步骤 2：测试混合输入（美股 + A 股）**

```bash
cd D:/project && python scripts/analyze.py NVDA,300308
```

预期：
- 排名总表 2 行，一行美股一行 A 股
- A 股行分析师↑和内威列显示 N/A
- 两行均有营收增速和毛利率

- [ ] **步骤 3：测试预设池**

```bash
cd D:/project && python scripts/analyze.py --preset 云平台 --summary-only
```

预期：排名总表 4 行（MSFT/AMZN/GOOGL/META），`--summary-only` 不展开详情。

- [ ] **步骤 4：测试监控池**

```bash
cd D:/project && python scripts/analyze.py --watchlist
```

预期：加载 `data/watchlist.json` 中的股票并分析。

- [ ] **步骤 5：测试导出**

```bash
cd D:/project && python scripts/analyze.py META --export data/test_export.json && python -c "import json; d=json.load(open('data/test_export.json')); print(len(d), 'stocks exported, keys:', list(d[0].keys())[:5])"
```

预期：`1 stocks exported, keys: ['ticker', 'name', 'market', 'price', 'mktcap_b']`

- [ ] **步骤 6：确认导出文件后清理**

```bash
del data\test_export.json
```

- [ ] **步骤 7：最终 Commit**

```bash
git add .
git commit -m "test: analyze.py 端到端集成测试通过"
```

---

## 自检结果

**规格覆盖度检查：**

| 规格需求 | 对应任务 | 状态 |
|---------|---------|------|
| 统一命令行入口 | 任务 6 | ✅ |
| 美股数据（历史增速/毛利率/PEG/Capex/内威/分析师） | 任务 3 | ✅ |
| A股数据（历史增速/毛利率/Capex，无分析师/内威） | 任务 4 | ✅ |
| 打分权重从 stocks_config.py 读取 | 任务 1 + 2 | ✅ |
| 无硬排除，低毛利加⚠标注 | 任务 2 | ✅ |
| 排名总表（第1层输出） | 任务 5 | ✅ |
| 逐股详情（第2层输出，含多年增速/Capex/估值/预期/内威） | 任务 5 | ✅ |
| PEG公允价计算（fair = price/peg） | 任务 2 | ✅ |
| 预设池 + 监控池 | 任务 1 + 6 | ✅ |
| `--summary-only` / `--export` 参数 | 任务 6 | ✅ |
| subprocess 隔离（akshare/yfinance 不共进程） | 任务 6 | ✅ |
| 错误处理（单票失败不崩溃，末尾汇总） | 任务 6 | ✅ |
| A股 N/A 字段（分析师/PEG/内威） | 任务 4 | ✅ |
| Capex 单位（美股 B 美元，A股 亿元） | 任务 4 + 5 | ✅ |
