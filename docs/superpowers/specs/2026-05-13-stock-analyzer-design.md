# Stock Analyzer — 设计规格

**版本**：v1.0  
**日期**：2026-05-13  
**状态**：已批准，待实现

---

## 1. 目标

构建统一的股票分析入口 `scripts/analyze.py`，支持美股 + A 股混合输入，输出包含打分排名、多年业务增长、估值差距、市场预期的完整分析报告。

**不在范围内**：行业扫描（industry_scanner.py）、Notion 推送（后期迭代）

---

## 2. 用法

```bash
# 混合输入（自动识别美股/A股）
python scripts/analyze.py NVDA,AMD,300308,MSFT

# 预设股票池
python scripts/analyze.py --preset 半导体设备
python scripts/analyze.py --preset 液冷散热

# 只看排名表（不展示逐股详情）
python scripts/analyze.py NVDA,AMD --summary-only

# 导出 JSON（供后续 Notion 推送用）
python scripts/analyze.py NVDA,AMD --export results.json
```

---

## 3. 文件结构

```
scripts/
├── analyze.py        ← 主入口：解析参数、调度、输出
├── _fetch_us.py      ← 美股数据层（仅 yfinance，standalone）
├── _fetch_a.py       ← A股数据层（仅新浪/akshare，standalone）
├── _score.py         ← 打分逻辑（纯计算，无网络，无 I/O）
└── _display.py       ← 格式化输出（终端）
```

**关键约束**：`_fetch_us.py` 和 `_fetch_a.py` 必须作为独立进程运行（subprocess），不能在同一 Python 进程中 import yfinance 和 akshare。

`analyze.py` 通过 subprocess 调用两个 fetcher，获取 JSON stdout，合并后传给 `_score.py` 和 `_display.py`。

---

## 4. 数据结构（StockData）

每只股票用以下 JSON 结构表示，两个 fetcher 输出同样的格式：

```json
{
  "ticker": "NVDA",
  "name": "Nvidia Corporation",
  "market": "US",
  "price": 950.0,
  "mktcap_b": 2350.0,

  "rev_growth_yoy": 1.22,
  "profit_growth_yoy": 1.45,
  "fwd_rev_growth": 0.28,
  "fwd_profit_growth": 0.35,

  "rev_history": [
    {"year": "FY2022", "rev_growth": 0.22, "profit_growth": 0.55, "gross_margin": 0.648},
    {"year": "FY2023", "rev_growth": 0.16, "profit_growth": -0.41, "gross_margin": 0.669},
    {"year": "FY2024", "rev_growth": 1.22, "profit_growth": 2.88, "gross_margin": 0.749}
  ],

  "gross_margin": 0.749,
  "pe_trailing": 45.0,
  "pe_forward": 28.0,
  "peg": 0.26,

  "from_52w_high_pct": -0.12,
  "price_52w_low": 480.0,
  "price_52w_high": 1050.0,

  "capex_history": [
    {"year": "FY2022", "capex_b": 1.83},
    {"year": "FY2023", "capex_b": 2.1},
    {"year": "FY2024", "capex_b": 3.2}
  ],
  "capex_trend": "increasing",

  "analyst_target_mean": 950.0,
  "analyst_count": 42,
  "analyst_upside_pct": 0.0,

  "insider_signal": "buying",
  "insider_net_3m_m": 15.0,

  "profit_quality": true,

  "data_quality": "full",
  "warnings": [],
  "fetch_error": null
}
```

**字段说明**：
- `rev_history`：近 3-4 年年报增速，用于趋势分析
- `capex_trend`：`"increasing"` / `"decreasing"` / `"stable"` / `null`
- `profit_quality`：利润增速 > 营收增速 = `true`
- `insider_signal`：近 3 月净买入为 `"buying"`，净卖出为 `"selling"`
- `data_quality`：`"full"` = 所有字段齐全，`"partial"` = 关键字段缺失（如 PEG、Forward PE）
- A 股字段限制：`fwd_rev_growth`、`fwd_profit_growth`、`analyst_target_mean`、`analyst_count` 通常为 `null`

---

## 5. 打分规则（_score.py）

满分 10 分（基础 9 分 + 加分项 1 分）。

### 权重配置（存于 stocks_config.py，随时微调）

权重以 dict 形式集中存放，修改配置文件即可生效，不用改代码：

```python
# stocks_config.py
SCORE_WEIGHTS = {
    "peg":            {"max": 3.0, "thresholds": [0.8, 1.5, 2.5]},
    "rev_growth":     {"max": 2.0, "thresholds": [0.50, 0.20, 0.05]},
    "gross_margin":   {"max": 2.0, "thresholds": [0.40, 0.20, 0.15]},
    "profit_quality": {"max": 1.0},
    "price_position": {"max": 1.0, "thresholds": [-0.40, -0.20, -0.05]},
    "capex_bonus":    0.5,
    "insider_bonus":  0.5,
}
```

### 基础分（9分，权重按配置读取）

| 指标 | 默认权重 | 规则 |
|------|---------|------|
| PEG | 3.0 | <0.8=满分, 0.8-1.5=2/3分, 1.5-2.5=1/3分, >2.5=0, null=0 |
| 营收增速（YoY） | 2.0 | >50%=满分, 20-50%=75%, 5-20%=50%, 0-5%=25%, <0=0 |
| 毛利率 | 2.0 | >40%=满分, 20-40%=75%, 15-20%=50%, <15%=0（但不排除，标注⚠） |
| 利润质量 | 1.0 | 利润增速>营收增速=满分, 相差<5pp=50%, 利润<营收=0 |
| 价格位置 | 1.0 | 距高点<-40%=满分, -20~-40%=70%, -5~-20%=40%, >-5%=0 |

### 加分项（各 +0.5）

- Capex 连续 2 年正增长：+0.5
- 内威近 3 月净买入信号（美股）：+0.5

### 无硬排除 — 改为警告标注

所有股票都进入排名。特殊情况在表格中标注 ⚠ 说明，不剔除：

| 情况 | 标注 |
|------|------|
| 毛利率 < 15% | ⚠ 低毛利（投资早期/来料加工型，需确认赛道逻辑） |
| 营收下滑 | ⚠ 营收负增长 |
| 利润亏损 | ⚠ 亏损阶段（确认是否为投入期） |
| PEG 缺失 | N/A（数据不足，不影响其他指标得分） |

### 评级

| 总分 | 评级 |
|------|------|
| ≥ 8.0 | 蓝-低洼 |
| 6.0-7.9 | 绿-合理 |
| 4.0-5.9 | 黄-观察 |
| < 4.0 | 红-规避 |

### PEG 公允价计算

```
# PEG = trailing_PE / EPS增速% → 当 PEG=1 时，PE=EPS增速%
# 推导：fair_price = current_price / peg_ratio
fair_price_peg1 = current_price / peg_ratio
upside_pct = (fair_price_peg1 / current_price - 1) × 100%
           = (1 / peg_ratio - 1) × 100%

# 示例：META PEG=0.51 → upside = (1/0.51 - 1) = +96%
# 示例：KLAC PEG=3.09 → upside = (1/3.09 - 1) = -68%（高估）
```

注：PEG=1 是公允基准。`peg_ratio` 为 null 时，该列显示 N/A。

---

## 6. 输出格式（_display.py）

### 第 1 层：排名总表

```
股票综合评分 (2026-05-13)  数据来源：实时查询
══════════════════════════════════════════════════════════════════════════════════
 # 代码    公司         评级      分  PEG  营收↑  利润↑  毛利率  距高点  PEG目标↑  分析师↑
 1 META   Meta        蓝-低洼  8.5 0.51  +22%  +35%  82%    -8%    +96%       +30%
 2 NVDA   Nvidia      绿-合理  7.8 0.26 +122% +145%  74%   -12%   +284%       +10%
 3 300308 中际旭创    绿-合理  6.9  N/A +105%  +87%  38%   -32%     N/A        N/A
 4 301358 湖南裕能⚠  红-规避  2.1  N/A   +5%   -8%  12%   -18%     N/A        N/A
         ⚠ 低毛利12%（磷酸铁锂正极，来料加工型），营收负增长
```

*所有股票都进入排名，警告标注在股票名后和下方说明行中。*

### 第 2 层：逐股详情（每只股票）

```
────────────────────────────────────────────
META  Meta Platforms  $540  (2026-05-13 实时)
────────────────────────────────────────────
业务增长（近3年年报）
  年份      FY2022   FY2023   FY2024   TTM
  营收增速     +1%    +16%     +22%    +19%   ← 稳定加速 ✅
  利润增速    -41%    +69%     +74%    +52%   ← 利润质量高 ✅
  毛利率     80.8%   80.5%   81.2%   81.8%   ← 持续上升 ✅

资本开支趋势
  FY2022: $32B → FY2023: $28B → FY2024: $39B  ← 2024加速 ✅

估值定位
  当前 PE: 28.3x  Forward PE: 17.0x  PEG: 0.51
  [PEG=1 公允价] $1060  当前 $540 → 上涨空间 +96%
  [分析师目标价] $701 均值（26家覆盖）→ 上涨空间 +30%

市场预期
  FY2025 预期：营收 +13%  利润 +18%
  历史 vs 预期：历史+22% vs 预期+13% → 市场偏保守 ⚠

内威信号
  近3月净买入: +$15M → 积极信号 ✅
────────────────────────────────────────────
```

---

## 7. 数据源与 Proxy 配置

| 数据类型 | 来源 | Proxy 规则 |
|---------|------|-----------|
| 美股价格/财务/分析师/内威 | yfinance | 走 VPN（无 NO_PROXY） |
| A股财报（利润表/资产负债表/现金流） | 新浪财经 API | `NO_PROXY='*'` |
| A股实时价格 | 新浪实时 API | `NO_PROXY='*'` |
| A股资本开支 | 新浪现金流量表 | `NO_PROXY='*'` |

---

## 8. 股票池管理

### 预设池（stocks_config.py 中维护）

核心稳定池，存放已经过基本验证的标的：

```python
# stocks_config.py
PRESETS = {
    "半导体设备": ["ASML", "AMAT", "LRCX", "KLAC", "ONTO", "688012", "002371", "688120", "688082", "688037", "688072", "300604"],
    "液冷散热":   ["VRT", "ETN", "GNRC", "002837", "301018", "300990", "600481", "000333"],
    "云平台":     ["MSFT", "AMZN", "GOOGL", "META"],
    "AI芯片":    ["NVDA", "AMD", "AVGO", "MRVL"],
    "CPO光模块": ["COHR", "LITE", "FN", "AAOI", "300308", "300394"],
    "存储HBM":   ["MU", "WDC", "STX"],
}
```

### 扩展监控池（data/watchlist.json，随时编辑）

用于跟踪新发现的高成长小公司，格式简单，直接编辑 JSON 文件即可加减：

```json
{
  "高成长新兴": {
    "tickers": ["SMCI", "CRDO", "AVAV"],
    "note": "待观察，增速高但体量小"
  },
  "A股新兴": {
    "tickers": ["301536", "688223"],
    "note": "新上市，数据不全但赛道对"
  }
}
```

**用法**：
```bash
python scripts/analyze.py --preset 半导体设备          # 预设池
python scripts/analyze.py --watchlist                  # 扩展监控池全部
python scripts/analyze.py --watchlist 高成长新兴        # 指定监控组
python scripts/analyze.py --preset 云平台 --watchlist  # 预设 + 监控池合并分析
```

预设池 vs 监控池的区别只体现在输出分组标签，评分规则完全相同。

---

## 9. 错误处理

- 单只股票获取失败：记录 `fetch_error`，继续处理其他股票，在输出末尾汇总失败列表
- 关键字段缺失（如 PEG=null）：该字段得分为 0，表格显示 `N/A`，`data_quality="partial"`
- 全部失败：输出错误信息并以非 0 退出码退出
- 每个 HTTP 请求超时：30 秒，最多 3 次重试

---

## 10. 已知限制

### A 股 vs 美股数据差异

| 数据项 | 美股 | A 股 | 原因 |
|--------|------|------|------|
| 历史营收/利润增速（多年） | ✅ | ✅ 新浪财报 | 两边都有年报数据 |
| 毛利率、ROE | ✅ | ✅ | 财报可算 |
| 实时价格、PE、PB | ✅ | ✅ | 新浪实时接口 |
| 资本开支趋势（Capex） | ✅ | ✅ 现金流量表 | 两边都有 |
| **分析师预期增速** | ✅ yfinance | ❌ N/A | 国内券商预测不对外开放 API |
| **分析师目标价** | ✅ | ❌ N/A | 同上 |
| **PEG**（基于Forward PE） | ✅ | ❌ 通常 N/A | Forward EPS 估值来自分析师，A股缺失 |
| **内威买卖记录** | ✅ SEC披露 | ⚠ 尝试接入 | akshare 有高管增减持，稳定性待验证 |

总结：A 股可以做"历史财务质量分析"，但无法做"分析师预期对比"和"内威信号"，这两列在 A 股输出中显示 N/A。

- yfinance 数据偶有延迟，非实时 tick 级别

---

## 11. 不在本版本范围内

- Notion 推送（后期迭代）
- 行业扫描（industry_scanner.py 保持独立）
- 历史价格图表
- DCF 估值
