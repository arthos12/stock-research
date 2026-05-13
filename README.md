# Stock Investment Research System

美股 + A 股量化投研系统。产业扫描 → 业绩筛选 → 估值技术面 → 决策。

## 环境

```bash
# Windows / Python 3.13
python -m pip install yfinance akshare pandas numpy

# 关键约束：akshare 和 yfinance 不能在同一个 Python 进程中 import
# 需要同时用 A 股和美股的场景，通过 subprocess 隔离（本项目已封装）
```

**代理规则**：
- A 股数据（新浪/akshare）：`os.environ["NO_PROXY"] = "*"`（国内直连）
- 美股数据（yfinance）：走 VPN，不设 NO_PROXY

## 快速开始

```bash
# 混合分析（自动识别美股/A股）
python scripts/analyze.py NVDA,AMD,300308,MSFT

# 预设股票池
python scripts/analyze.py --preset AI芯片
python scripts/analyze.py --preset 半导体设备
python scripts/analyze.py --list-presets

# 监控池
python scripts/analyze.py --watchlist              # 全部监控池
python scripts/analyze.py --watchlist 高成长新兴    # 指定组

# 只看排名表
python scripts/analyze.py NVDA,AMD --summary-only

# 导出 JSON（供 Notion 或其他 bot 消费）
python scripts/analyze.py NVDA,AMD --export data/results.json
```

## 输出内容

每只股票输出**六个维度**（bot 可从 JSON 提取）：

| 维度 | 字段 | 说明 |
|------|------|------|
| 估值 | `score` `grade` `peg` `pe_trailing` `pe_forward` `peg_upside_pct` | PEG<0.8 低洼，>2.5 过热 |
| 业绩 | `rev_growth_yoy` `rev_growth_qoq` `profit_growth_yoy` `profit_growth_qoq` `rev_history` | 季报 YoY/QoQ，趋势表 |
| 质量 | `gross_margin` `profit_quality` | 毛利率<15% 警告，利润>营收=良性 |
| 价格位置 | `from_52w_high_pct` `analyst_upside_pct` | 距52周高点，分析师目标 |
| 技术面 | `kline.ma20/60/120` `kline.macd_signal` `kline.rsi14` `kline.boll_position` `kline.trend` | MA均线、MACD金叉死叉、RSI超买超卖、布林带、趋势 |
| 赛道 | `sector` | 从 SECTOR_MAP 映射（可扩展） |

## 项目结构

```
D:\project\
├── scripts/
│   ├── analyze.py          ← 主入口：参数解析、subprocess 调度、打分、输出
│   ├── _score.py           ← 打分引擎（纯计算，无网络）
│   ├── _display.py         ← 格式化输出（排名表 + 逐股详情）
│   ├── _fetch_us.py        ← 美股数据层（yfinance，独立子进程）
│   ├── _fetch_a.py         ← A 股数据层（akshare+新浪，独立子进程）
│   ├── _kline.py           ← K 线技术指标（MA/MACD/RSI/布林带/量比，纯计算）
│   ├── growth_scanner.py   ← 美股+港股增长扫描
│   ├── growth_scanner_a.py ← A 股增长扫描（新浪后端）
│   ├── price_context.py    ← 实时价格+52周区间+PEG快照
│   ├── industry_scanner.py ← A 股行业批量扫描（5 指标评分）
│   └── us_sector_scanner.py← 美股产业扫描
├── stocks_config.py        ← 中心配置：权重/预设池/赛道映射/Notion token
├── data/
│   └── watchlist.json      ← 扩展监控池（手编 JSON）
├── tests/                  ← 测试文件
├── memory/                 ← 持久化记忆（bot 会话间共享上下文）
├── docs/                   ← 策略文档、分析经验教训
└── CLAUDE.md               ← Claude Code 项目指令
```

## 股票池管理

**预设池**（`stocks_config.py` → `PRESETS`）：
```python
"AI芯片":    ["NVDA", "AMD", "AVGO", "MRVL"],
"云平台":    ["MSFT", "AMZN", "GOOGL", "META"],
"存储HBM":  ["MU", "WDC", "STX"],
"半导体设备": ["ASML", "AMAT", "LRCX", "KLAC", "ONTO", "688012", ...],
"CPO光模块": ["COHR", "LITE", "FN", "AAOI", "300308", "300394"],
"液冷散热":  ["VRT", "ETN", "GNRC", "002837", ...],
```

**监控池**（`data/watchlist.json`，随时编辑）：
```json
{
  "高成长新兴": {"tickers": ["SMCI", "CRDO"], "note": "增速高但体量小"},
  "A股新兴":   {"tickers": ["301536"], "note": "新上市，数据可能不全"}
}
```

**赛道映射**（`stocks_config.py` → `SECTOR_MAP`）：个股→赛道的一对一映射，可随时扩展。

## 打分规则

权重存于 `stocks_config.py` → `SCORE_WEIGHTS`，修改配置文件即生效：

| 指标 | 权重 | 计算方式 |
|------|------|---------|
| PEG | 3.0 | <0.8=3, 0.8-1.5=2, 1.5-2.5=1, >2.5=0 |
| 营收增速（YoY） | 2.0 | >50%=2, 20-50%=1.5, 5-20%=1, 0-5%=0.5 |
| 毛利率 | 2.0 | >40%=2, 20-40%=1.5, 15-20%=1, <15%=0+⚠ |
| 利润质量 | 1.0 | 利润增速>营收=1, 相差<5pp=0.5 |
| 价格位置 | 1.0 | <-40%=1, -20~-40%=0.7, -5~-20%=0.4 |
| Capex 奖金 | +0.5 | 连续 2 年正增长 |
| 内威奖金 | +0.5 | 近 3 月净买入（仅美股） |

评级：≥8.0 蓝-低洼 | ≥6.0 绿-合理 | ≥4.0 黄-观察 | <4.0 红-规避

**无硬排除**：低毛利/亏损公司保留在排名中，标注 ⚠ 警告。

## 数据源

| 数据类型 | 美股 | A 股 |
|---------|------|------|
| 财报（利润表/负债表/现金流） | yfinance quarterly_financials | 新浪 `stock_financial_report_sina` |
| 实时价格/PE/市值 | yfinance info | 新浪日线 + yfinance PE 补充 |
| 分析师预期/目标价 | yfinance info | ❌ N/A |
| PEG | yfinance info（基于 Forward PE） | ❌ 通常 N/A |
| 内威交易 | yfinance insider_transactions | ❌ N/A |
| K 线日线 | yfinance history(1y) | akshare stock_zh_a_daily |

## Bot 使用指南

### 作为子进程调用脚本

任何能执行 shell 命令的 bot 都可以调用本项目的脚本：

```python
import subprocess, json, sys

# 调用 analyze.py
result = subprocess.run(
    [sys.executable, "D:/project/scripts/analyze.py", "NVDA,300308", "--export", "data/out.json"],
    stdout=subprocess.PIPE, stderr=None, text=True, encoding="utf-8", timeout=300
)
data = json.loads(result.stdout)  # 或读 data/out.json
```

### 直接 import 单个模块

在不违反 akshare/yfinance 冲突的前提下：

```python
import sys
sys.path.insert(0, "D:/project")
sys.path.insert(0, "D:/project/scripts")

from stocks_config import SCORE_WEIGHTS, PRESETS, SECTOR_MAP
from _score import score_stock, grade, compute_peg_upside
from _kline import compute_kline
```

### JSON 输出字段参考

`--export` 导出的 JSON 中每只股票的完整字段：

```json
{
  "ticker": "NVDA", "name": "NVIDIA Corporation", "market": "US",
  "sector": "AI芯片", "report_period": "2026Q1",
  "price": 950.0, "mktcap_b": 2350.0,
  "rev_growth_yoy": 1.22, "rev_growth_qoq": 0.15,
  "profit_growth_yoy": 1.45, "profit_growth_qoq": 0.20,
  "gross_margin": 0.749, "profit_quality": true,
  "pe_trailing": 45.0, "pe_forward": 28.0, "peg": 0.26,
  "from_52w_high_pct": -0.12, "peg_upside_pct": 2.84,
  "analyst_target_mean": 950.0, "analyst_upside_pct": 0.0,
  "capex_trend": "increasing", "insider_signal": "buying",
  "data_quality": "full", "warnings": [],
  "grade": "蓝-低洼", "score": 8.5,
  "kline": {
    "ma20": 850.0, "ma60": 720.0, "ma120": 580.0,
    "ma_position": ">MA20 >MA60 >MA120",
    "macd_dif": 85.0, "macd_dea": 60.0, "macd_hist": 50.0,
    "macd_signal": "bullish",
    "rsi14": 72.5, "rsi_signal": "overbought",
    "boll_upper": 1050.0, "boll_mid": 850.0, "boll_lower": 650.0,
    "boll_position": "upper_zone", "boll_pct_b": 0.75,
    "vol_ratio": 1.2, "vol_signal": "normal",
    "trend": "uptrend", "pct_20d": 0.12
  }
}
```

## 记忆系统 SOP

### 记忆文件 (`memory/`)

| 文件 | 类型 | 更新时机 |
|------|------|---------|
| `project_investment_philosophy.md` | project | 投资哲学/框架/排除原则变化时 |
| `project_valuation_framework.md` | project | 估值方法/PEG 参数调整时 |
| `project_tasks.md` | project | 有新任务或任务完成时 |
| `feedback_*.md` | feedback | 用户的纠正/确认/偏好 |
| `rule_*.md` | reference | 新规则或约束 |

### 更新 SOP（每次会话结束前）

```
1. 查看改动：git diff --stat
2. 按映射表更新对应记忆文件：
   - 新建/修改脚本     → README.md § 项目结构 + CLAUDE.md § Key scripts
   - 发现数据源问题     → README.md § 数据源
   - 优化投资方法       → memory/project_investment_philosophy.md
   - 修 bug            → docs/analysis_lessons.md
   - 用户新偏好         → memory/feedback_*.md
   - 完成任务           → memory/project_tasks.md
3. git commit（等用户确认）
```

### 记忆格式

```markdown
---
name: short-slug
description: 一句话摘要（用于检索匹配）
metadata:
  type: project  # user / feedback / project / reference
---

正文。feedback/project 类型用 Why / How to apply 结构。
链接相关记忆用 [[other-memory-name]]。
```

### 更新原则

- 只保存**非显而易见的**信息（代码结构/文件路径从代码本身读，不存记忆）
- 覆盖旧信息而非追加重复内容
- 验证记忆中的函数/文件路径是否仍然存在

## 其他 bot 接入检查清单

接入本项目的 bot 应能在以下场景工作：

- [ ] 能执行 `python scripts/analyze.py --help`
- [ ] 能正确设置代理（A 股 NO_PROXY，美股走 VPN）
- [ ] 能读懂 `stocks_config.py` 中的配置
- [ ] 能处理 akshare/yfinance 冲突（不 import 两者到同一进程）
- [ ] 能读 `memory/` 目录获取上下文
- [ ] 能按 SOP 在会话结束时更新记忆
