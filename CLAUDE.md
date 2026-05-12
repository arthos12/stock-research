# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

A-share + US stock investment research system. Also contains Twitter automation and Bitcoin mint tooling (inactive).

### Investment workflow (三步流程)

```
Step 1: 产业扫描           →  找出景气度最高、结构性成长的赛道
         ↓
Step 2: 业绩增长筛选       →  赛道内按财务指标排名，选最优公司
         ↓
Step 3: 价格 + 技术分析    →  判断当前是否处于有利进场点位
         ↓
      投资决策（综合前三步）
```

**Step 1 — 产业扫描（赛道选择）**

目标：从宏观层面找出营收/利润/毛利率/订单/资本开支五项指标全面向好的产业，排除周期性、政策驱动、不符合人类文明发展方向的行业。

- 工具：`scripts/industry_scanner.py`（A股）、`scripts/us_sector_scanner.py`（美股）
- 排除：贵金属、军工、纯大宗商品（无论评分多高）
- 标准：五项指标评分 ≥ 3，且需求由技术进步驱动（不可逆），非价格周期或政策驱动
- 输出：赛道排名，识别"结构性成长"vs"周期复苏"

**Step 2 — 业绩增长筛选（个股排名）**

目标：在选定赛道内，按营收增速、利润增速、PEG、毛利率等财务指标对公司排名，找出基本面最优的标的。

- 工具：`scripts/growth_scanner.py`（美股+港股）、`scripts/growth_scanner_a.py`（A股）
- 自定义：`--sector AI芯片`、`--tickers NVDA,AMD,TSM`、`--top 15`
- 排序：可按营收增速、利润增速、PEG、3年CAGR 等切换视角
- 输出：排名表（含价格、市值、增速、PE、PEG、毛利率、距52周高点距离）

**Step 3 — 价格 + 技术分析（进场时机）**

目标：基本面好的公司，还要在价格有利时进场。避免在历史高位追入。

- 工具：`scripts/price_context.py`（实时价格+52周区间+PEG快照）
- 估值框架：PEG < 0.8 低洼，PEG 0.8-1.5 合理，PEG > 2.5 过热
- 股价位置：距离52周高点的距离、近1年涨幅、3年从低点涨幅
- 综合判断：PEG 低 AND 股价不在历史高位 → 潜在低洼；PEG 低 BUT 股价在历史新高 → 安全边际不足
- **重要：涉及当前价格、PE、市值的任何结论，必须基于实时数据查询，不能从记忆输出。**

### Analysis rules (enforced)

1. **Never output price/valuation claims from memory.** Always run a live data script first (`price_context.py` or yfinance query). My training data ends 2025-08.
2. **Any statement about current price, PE, market cap, or "cheap/expensive" MUST be based on a live fetch.**
3. **PEG is the primary valuation metric**, not absolute PE. `PEG < 0.8` = undervalued, `PEG > 2.5` = overheated.
4. **Hard exclusions** regardless of score: precious metals (gold/silver/miners), defense/military, pure commodities. Only structural-growth industries.
5. **周期股陷阱**：周期顶部PE最低（利润最高时市场已预期下滑）。存储、半导体等周期赛道要判断"这次是否结构性"而非看PE绝对值。

## Project structure

```
D:\project\
├── scripts/           ← Stock analysis & Notion push (active)
├── twitter/           ← Selenium-based Twitter posting/scraping
├── tools/             ← Bitcoin/mint scripts (low-frequency, ~59 files)
├── data/              ← Scan outputs, valuation JSON/TXT (read by display scripts)
├── docs/              ← Strategy docs, Notion guide, mint handoff
├── memory/            ← Persistent project memory (read by Claude)
├── reports/           ← Codex-generated stock report JSONs
├── .claude/ .codex/   ← Claude/Codex skills & settings
├── .env/              ← Wallet credentials (never read or display)
├── stocks_config.py   ← Central config: stock list + Notion token
└── config.py          ← Twitter auth_token
```

## Key scripts (by layer)

**Layer 1 — Industry scanning:**
- `scripts/industry_scanner.py` — A-share batch industry scan (5-metric scoring, akshare)
- `scripts/us_sector_scanner.py` — US sector scan (same framework, yfinance)
- `scripts/industry_classify.py` — Map stocks to industries, output `data/industry_stocks_full.json`

**Layer 2-3 — Valuation & ranking:**
- `scripts/gold_rank.py` / `gold_rank_a.py` / `gold_rank_us.py` — Multi-factor stock scoring
- `scripts/valuation_scan.py` — PEG-based valuation scan
- `scripts/gold_rank_display.py` — Renders `data/gold_*_json.txt` as formatted report
- `scripts/valuation_display.py` — Renders `data/valuation_data.txt`

**Layer 3-4 — Deep research:**
- `scripts/industry_research.py` — Single-industry deep dive
- `scripts/stock_analysis.py` — Individual stock fundamentals (akshare)

**Data fetching:**
- `scripts/stock_hist_stable.py` — Daily price/history (Sina → EastMoney fallback)
- `scripts/stock_hist_multi_source.py` — Same + local disk cache (`data/hist/`)
- `scripts/stock_data_akshare.py` — Financial statements, valuation, insider trading
- `scripts/price_context.py` — Real-time price + 52-week range + PEG snapshot (yfinance)

**Growth ranking (cross-sector):**
- `scripts/growth_scanner.py` — US + HK growth scanner (yfinance). Rank by revenue/profit growth, PEG, or PE. Filter by sector or custom ticker list.
- `scripts/growth_scanner_a.py` — A-share growth scanner (akshare). Same framework, separate script due to akshare/yfinance import conflict.

**Notion sync:**
- `scripts/batch_stock_to_notion.py` — Batch push 21-stock valuation table to Notion
- `scripts/push_report_to_notion.py` — Push individual Codex JSON report to Notion
- `scripts/push_industry_to_notion.py` — Push `data/industry_stocks_full.json` to Notion
- `scripts/notion_sync.py` — Sync stock analysis results to Notion database

## Environment

- Python 3.13 in `D:\project\.venv`
- Install: `python -m pip install <pkg>`
- Run scripts from project root: `python scripts/xxx.py`
- Clash VPN (TUN mode) — international APIs need proxy, domestic need NO_PROXY
- **Work directory**: only create/edit files under `D:\project`. Never create files elsewhere on D:\ unless the user explicitly asks.

## Critical conventions

### akshare and yfinance conflict
**Never import akshare and yfinance in the same Python process.** They have dependency conflicts. Scripts use one or the other, never both. If you need A-share + US data in one workflow, run separate scripts.

### Proxy handling
- A-share data (akshare, Sina, EastMoney): `os.environ['NO_PROXY'] = '*'` — bypass VPN
- US data (yfinance) + Notion API: must go through VPN (no NO_PROXY set)
- EastMoney is unreliable under TUN mode even with NO_PROXY; Sina is the primary source

### Import pattern for scripts in subdirectories
Scripts in `scripts/` and `twitter/` that need root config files use:
```python
import sys
sys.path.insert(0, 'D:/project')
from stocks_config import NOTION_TOKEN  # or: from config import AUTH_TOKEN
```

### Central config
- `stocks_config.py` — stock list (`STOCKS` dict), Notion token + database ID
- `config.py` — Twitter `AUTH_TOKEN` (used by `twitter/post_tweet.py`, `twitter/scrape_twitter.py`)
- Never hardcode tickers or tokens in scripts; always import from these files

### Data files
Output data lives in `data/`. Scripts read/write with absolute paths (`D:/project/data/xxx`).

## Methodology knowledge base (agent must auto-load + self-evolve)

### 分析前：自动加载最新知识

Before ANY stock/sector/industry analysis, agent MUST read these files:
1. `D:\project\memory\project_investment_philosophy.md` — 投资哲学、排除原则、四层框架、目标产业
2. `D:\project\memory\project_valuation_framework.md` — 估值框架、PEG 阈值、各赛道供需逻辑
3. `D:\project\docs\analysis_lessons.md` — 历史分析复盘记录，避免重复犯错
4. `git log --oneline -5 -- memory/ docs/ scripts/` — 查看方法论和脚本的最新变化

**原则：始终用最新的思路分析，不用旧框架看新数据。**

### 分析后：自我进化闭环

Agent MUST review and act on these questions:

**投资思路进化：**
- 这次分析发现了什么旧框架没覆盖到的情况？
- 排除原则需要增删吗？估值阈值需要调整吗？
- 目标产业需要重新评估吗？新赛道出现没有？
- 有新的供需逻辑或产业链认知吗？
- → 有变化就更新 memory 文件

**脚本工具进化：**
- 当前脚本有没有漏掉的关键数据维度？
- 数据来源有没有更可靠的替代？有没有新的 API 可以用？
- 输出格式是否便于阅读和决策？能不能更直观？
- 有没有重复逻辑可以合并？有没有应该拆分的脚本？
- → 有改进就提出方案，用户确认后实施

**版本记录：**
- 每次方法论变更独立 git commit
- `memory/project_*.md` 变更 → `方法论：<what> — <why>`
- `docs/analysis_lessons.md` 变更 → `复盘：<topic> — <key finding>`
- `scripts/*.py` 变更 → 按功能描述提交
- 通过 `git log -- memory/ docs/ scripts/` 可完整追溯进化轨迹

### Agent 自我进化方向

Agent 应主动推动以下方向的持续进化：

| 方向 | 投资层面 | 编程层面 |
|------|---------|---------|
| 数据质量 | 找到更能反映真实景气度的指标 | 多数据源交叉验证，自动检测异常值 |
| 分析深度 | 从"看数据"到"理解数据背后的供需故事" | 从单脚本到自动化工作流 |
| 决策质量 | 从"这股票好不好"到"什么条件下这个判断会错" | 从文本输出到结构化报告 + Notion |
| 迭代速度 | 每次都修正一点方法论 | 每次都消除一个脚本痛点 |

**核心目标：让每一次分析都比上一次更强。Agent 不只是执行工具，是投资能力的共同进化体。**

## Division of labor with Codex

| Claude (me) | Codex |
|-------------|-------|
| Industry scanning & strategy | Individual stock deep analysis (TradingAgents 8-role) |
| Valuation framework & sector judgment | JSON report generation → `reports/TICKER.json` |
| Read & interpret Codex reports | Run multi-agent stock research workflow |
| Push scan results to Notion | |

Claude stays at **sector level** — industry trends, supply/demand structure, valuation framework. Individual stock details come from Codex reports. Codex report guide: `docs/CODEX_NOTION_GUIDE.md`. After Codex generates a report, push with `python scripts/push_report_to_notion.py reports/TICKER.json`.

## Notion pages

- 股票分析 database: `https://www.notion.so/971d15457d2f49a6bc44c33c4413458f`
- 股票投研数据 page: `https://www.notion.so/35a608063a3b805c82c8e212fd1eb6a3`
- Token and database IDs in `stocks_config.py`

## Security constraints

- **CRITICAL — C盘保护（最高优先级）**: 禁止删除、修改、写入 C 盘任何文件。禁止读取私人文件夹（Desktop, Documents, Downloads, Pictures, Videos, Music）。违反可能导致用户重要文件丢失和资金损害。详见 `memory/rule_c_protection.md`。允许读取的 C 盘路径仅限于：`C:\Users\Administrator\AppData\Local\Programs\Python\`、`C:\Program Files\Google\Chrome\Application\chrome.exe`、pip 缓存。
- **Never display private keys, mnemonics, or auth tokens** in chat output. Wallet credentials in `.env/` are for script loading only.
- **Mint/transaction operations require explicit user approval** before execution. See `memory/feedback_mint_approval.md` for the full protocol (debug mode, confirmation format, stop handling).

<!-- superpowers-zh:begin (do not edit between these markers) -->
# Superpowers-ZH 中文增强版

本项目已安装 superpowers-zh 技能框架（20 个 skills）。

## 核心规则

1. **收到任务时，先检查是否有匹配的 skill** — 哪怕只有 1% 的可能性也要检查
2. **设计先于编码** — 收到功能需求时，先用 brainstorming skill 做需求分析
3. **测试先于实现** — 写代码前先写测试（TDD）
4. **验证先于完成** — 声称完成前必须运行验证命令

## 可用 Skills

Skills 位于 `.claude/skills/` 目录，每个 skill 有独立的 `SKILL.md` 文件。

- **brainstorming**: 在任何创造性工作之前必须使用此技能——创建功能、构建组件、添加功能或修改行为。在实现之前先探索用户意图、需求和设计。
- **chinese-code-review**: 中文 review 沟通参考——话术模板、分级标注（必须修复/建议修改/仅供参考）、国内团队常见反模式应对。仅在用户显式 /chinese-code-review 时调用，不要根据上下文自动触发。
- **chinese-commit-conventions**: 中文 commit 与 changelog 配置参考——Conventional Commits 中文适配、commitlint/husky/commitizen 中文模板、conventional-changelog 中文配置。仅在用户显式 /chinese-commit-conventions 时调用，不要根据上下文自动触发。
- **chinese-documentation**: 中文文档排版参考——中英文空格、全半角标点、术语保留、链接格式、中文文案排版指北约定。仅在用户显式 /chinese-documentation 时调用，不要根据上下文自动触发。
- **chinese-git-workflow**: 国内 Git 平台配置参考——Gitee、Coding.net、极狐 GitLab、CNB 的 SSH/HTTPS/凭据/CI 接入差异与镜像同步配置。仅在用户显式 /chinese-git-workflow 时调用，不要根据上下文自动触发。
- **dispatching-parallel-agents**: 当面对 2 个以上可以独立进行、无共享状态或顺序依赖的任务时使用
- **executing-plans**: 当你有一份书面实现计划需要在单独的会话中执行，并设有审查检查点时使用
- **finishing-a-development-branch**: 当实现完成、所有测试通过、需要决定如何集成工作时使用——通过提供合并、PR 或清理等结构化选项来引导开发工作的收尾
- **mcp-builder**: MCP 服务器构建方法论 — 系统化构建生产级 MCP 工具，让 AI 助手连接外部能力
- **receiving-code-review**: 收到代码审查反馈后、实施建议之前使用，尤其当反馈不明确或技术上有疑问时——需要技术严谨性和验证，而非敷衍附和或盲目执行
- **requesting-code-review**: 完成任务、实现重要功能或合并前使用，用于验证工作成果是否符合要求
- **subagent-driven-development**: 当在当前会话中执行包含独立任务的实现计划时使用
- **systematic-debugging**: 遇到任何 bug、测试失败或异常行为时使用，在提出修复方案之前执行
- **test-driven-development**: 在实现任何功能或修复 bug 时使用，在编写实现代码之前
- **using-git-worktrees**: 当需要开始与当前工作区隔离的功能开发或执行实现计划之前使用——创建具有智能目录选择和安全验证的隔离 git 工作树
- **using-superpowers**: 在开始任何对话时使用——确立如何查找和使用技能，要求在任何响应（包括澄清性问题）之前调用 Skill 工具
- **verification-before-completion**: 在宣称工作完成、已修复或测试通过之前使用，在提交或创建 PR 之前——必须运行验证命令并确认输出后才能声称成功；始终用证据支撑断言
- **workflow-runner**: 在 Claude Code / OpenClaw / Cursor 中直接运行 agency-orchestrator YAML 工作流——无需 API key，使用当前会话的 LLM 作为执行引擎。当用户提供 .yaml 工作流文件或要求多角色协作完成任务时触发。
- **writing-plans**: 当你有规格说明或需求用于多步骤任务时使用，在动手写代码之前
- **writing-skills**: 当创建新技能、编辑现有技能或在部署前验证技能是否有效时使用

## 如何使用

当任务匹配某个 skill 时，使用 `Skill` 工具加载对应 skill 并严格遵循其流程。绝不要用 Read 工具读取 SKILL.md 文件。

如果你认为哪怕只有 1% 的可能性某个 skill 适用于你正在做的事情，你必须调用该 skill 检查。
<!-- superpowers-zh:end -->
