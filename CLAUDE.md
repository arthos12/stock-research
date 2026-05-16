# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

A-share + US stock investment research system. Also contains Twitter automation and Bitcoin mint tooling (inactive).

---

## 通用规则（所有任务都生效）

### C盘保护（最高优先级）
- 禁止删除、修改、写入 C 盘任何文件
- 禁止读取私人文件夹（Desktop/Documents/Downloads/Pictures/Videos/Music）
- 允许读取：`C:\Users\Administrator\AppData\Local\Programs\Python\`、`C:\Program Files\Google\Chrome\Application\chrome.exe`
- 记忆系统只用 `d:\project\memory\`，不得向 C 盘写入

### 编码基础规范
- 路径用正斜杠：`D:/project/`
- 文件 I/O 指定 `encoding="utf-8"`
- HTTP 请求超时 30s，try/except 包住
- akshare 和 yfinance 不可同一进程

---

## 记忆更新 SOP

**触发词**：`更新记忆`、`记住`、`记录`、`记一下`、`存一下`

### 何时写
- 发现新规律/踩了新坑 → 立即写，不等会话结束
- 用户纠正了我的方法 → 立即写
- 分析流程或工具能力边界变化 → 立即写

### 写到哪里
| 触发事项 | 目标文件 |
|---------|---------|
| 编码偏好/新坑 | `memory/feedback.md` |
| 投资排除原则/判断框架 | `memory/project_investment_philosophy.md` |
| PEG 阈值/估值逻辑调整 | `memory/project_valuation_framework.md` |
| 分析流程/工具能力变化 | `memory/workflow.md` |
| 做出了可验证的投资判断 | `docs/accuracy_log.md` |
| 发现了分析方法论教训 | `docs/analysis_lessons.md` |

### 写什么
每次写入必须包含：
1. 具体是什么
2. 为什么
3. 如何执行

### 确认机制
- 新规则写入后 → 提示用户确认
- 确认后标记 `confirmed: true, confirmed_date: YYYY-MM-DD`
- 已确认的规则下次自动执行，不提示

### 不存储
- 个股当前价格/PE/PEG（跑脚本）
- 任务完成记录（git log）
- 本次会话临时上下文

---

## 写代码 SOP

**触发词**：`写代码`、`修改`、`脚本`、`报错`、`bug`、`fix`

### 流程
1. 理解上下文 → 用 `Skill(systematic-debugging)` 分析问题（如已有 bug）
2. 写测试 → 用 `Skill(test-driven-development)` 先写测试
3. 实现代码
4. 验证 → 用 `Skill(verification-before-completion)` 真数据跑过才算完成

### 编码规范（防 bug）
- 路径正斜杠 `D:/project/`、encoding="utf-8"、API 超时 30s
- 改完脚本必须检查：空数据会不会崩？API 挂了自己知道吗？变量名还准确吗？
- 精简代码，不过度抽象：三行相似代码优于提前抽象

### Debug checklist
1. 读 traceback，不猜
2. 编码错误？→ 检查文件里的中文
3. import 错误？→ 检查 akshare/yfinance 冲突、sys.path
4. 网络错误？→ 检查 proxy（NO_PROXY vs VPN）
5. 数据错误？→ print 原始 API 响应，检查结构
6. 修根因，不修症状

### Skill 调用时刻
| 时机 | 调 Skill |
|------|---------|
| 写新功能前 | `brainstorming` |
| 写代码前 | `test-driven-development` |
| 遇到 bug | `systematic-debugging` |
| 声称完成前 | `verification-before-completion` |

---

## 投资分析 SOP

**触发词**：`分析`、`选股`、`扫描`、`估值`、`赛道`、`产业`

### 三步流程
```
Step 1: 产业扫描
         ↓
Step 2: 业绩增长筛选
         ↓
Step 3: 价格 + 技术分析
         ↓
      投资决策
```

### Step 1 — 产业扫描
- 工具：`python scripts/industry_scanner.py`（A股）/ `python scripts/us_sector_scanner.py`（美股）
- **排除（自动执行，不问）**：贵金属、国防军工、纯大宗商品
- 五指标评分 ≥ 3，且需求由技术进步驱动（不可逆）
- 识别"结构性成长"vs"周期复苏"

### Step 2 — 业绩增长筛选
- 工具：`python scripts/growth_scanner.py`（美股+港股）/ `python scripts/growth_scanner_a.py`（A股）
- 按营收增速、利润增速、PEG、毛利率排名
- 自定义：`--sector AI芯片`、`--tickers NVDA,AMD`、`--top 15`

### Step 3 — 价格 + 技术分析
- 工具：`python scripts/price_context.py`
- **估值框架**：PEG < 0.8 低洼，PEG 0.8-1.5 合理，PEG > 2.5 过热
- 股价位置：距离52周高点多远？近1年涨幅？
- **低洼标准**：PEG低 AND 股价不在历史高位
- **重要**：涉及当前股价/PE/市值，必须跑脚本，不从记忆输出

### 数据优先级
1. 脚本（growth_scanner.py / growth_scanner_a.py）
2. WebSearch 补充季报
3. 禁止直接用新闻里的价格/年报数字

### 排除规则（自动应用）
- 贵金属/国防军工 → 一律排除
- PEG > 2.5 → 过热跳过
- 周期股（存储/半导体）→ 判断"结构性还是周期性"，不看PE绝对值

---

## Project structure

```
D:\project\
├── scripts/           ← Stock analysis & Notion push
├── twitter/           ← Selenium Twitter posting
├── tools/             ← Bitcoin/mint scripts
├── data/              ← Scan outputs, valuation JSON
├── docs/              ← Strategy docs, Notion guide
├── memory/            ← Persistent project memory
├── reports/           ← Codex stock reports
├── .claude/ .codex/   ← Claude/Codex skills & settings
├── .env/              ← Wallet credentials
├── stocks_config.py   ← Stock list + Notion token
└── config.py          ← Twitter AUTH_TOKEN
```

---

## Key scripts

| 脚本 | 用途 |
|------|------|
| `scripts/industry_scanner.py` | A股行业批量扫描 |
| `scripts/us_sector_scanner.py` | 美股产业批量扫描 |
| `scripts/growth_scanner.py` | 美股+港股增长扫描（yfinance） |
| `scripts/growth_scanner_a.py` | A股增长扫描（新浪后端） |
| `scripts/price_context.py` | 实时价格+52周+PEG快照 |
| `scripts/batch_stock_to_notion.py` | 批量推送Notion |
| `scripts/push_report_to_notion.py` | 单股报告推送Notion |

---

## Environment

- Python 3.13 in `D:\project\.venv`
- Clash VPN (TUN mode): 国际API走代理，国内API bypass
- 工作目录：只操作 `D:\project`

---

## Notion pages

- 股票分析 database: `https://www.notion.so/971d15457d2f49a6bc44c33c4413458f`
- 股票投研数据 page: `https://www.notion.so/35a608063a3b805c82c8e212fd1eb6a3`

---

## Task tracking

说"看任务"、"继续任务"、"还有哪些没做"时 → 先读 `memory/project_tasks.md`

---

## 记忆文件索引（按需引用）

| 文件 | 作用 |
|------|------|
| `memory/project_investment_philosophy.md` | 排除原则/选股框架 |
| `memory/project_valuation_framework.md` | PEG阈值/低洼标准 |
| `memory/workflow.md` | 三步流程/工具清单 |
| `memory/feedback.md` | 编码偏好/用户习惯 |
| `memory/rule_c_protection.md` | C盘保护规则 |
| `memory/project_tasks.md` | 任务清单 |

---

## Division of labor

| Claude（我） | Codex |
|-------------|-------|
| 产业扫描和赛道判断 | 个股深度分析（8角色） |
| 增长扫描和排名 | JSON报告 → `reports/TICKER.json` |
| 价格位置和估值框架 | |
| 最终综合解读 | |

---

## Security constraints

- **Never display private keys, mnemonics, or auth tokens** in chat output
- **Mint/transaction operations require explicit user approval** before execution
- 见 `memory/feedback_mint_approval.md` 完整协议