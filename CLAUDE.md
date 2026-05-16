# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

A-share + US stock investment research system. Also contains Twitter automation and Bitcoin mint tooling (inactive).

## Session Protocol（会话启动即激活，全程自动执行）

### 记忆自我更新原则

**记方法，不记结果。** 以下三类事项发生变化时，立即更新对应记忆文件，不等到会话结束：

| 触发事项 | 立即更新 |
|---------|---------|
| 写代码时发现更好的模式、约定或踩了新坑 | `memory/feedback.md` |
| 投资分析思路、判断框架、排除原则有新认知 | `memory/project_investment_philosophy.md` |
| PEG 阈值、估值逻辑、选股标准调整 | `memory/project_valuation_framework.md` |
| 分析流程或工具能力边界发生变化 | `memory/workflow.md` |
| SOP 本身需要优化 | 本文件（CLAUDE.md） |
| 用户纠正了我的方法或表达了新偏好 | `memory/feedback.md` |
| 做出了可验证的投资判断 | `docs/accuracy_log.md` |
| 发现分析方法论教训 | `docs/analysis_lessons.md` |

**新原则/方法发现后，先判断写到哪里：**

| 问题 | 答案 | 写到哪里 |
|------|------|---------|
| 这条规则每次执行都该生效吗？ | 是 | **CLAUDE.md 对应约束模块** |
| 这是背景、历史、详细推导吗？ | 是 | memory 文件 |
| 两者都是？ | — | CLAUDE.md 写规则，memory 写原因 |

**原因：memory 文件需要主动读取才生效；CLAUDE.md 每次自动注入，是唯一可靠的约束来源。重要规则只写在 memory 文件里，下次会话如果没读到，约束就失效。**

每次写入时包含：① 具体是什么 ② 为什么 ③ 如何执行

不存储：个股当前价格/PE/PEG（跑脚本）、任务完成记录（git log）、本次会话临时上下文。

### 会话开始时加载

**股票分析类任务（分析前顺序执行）：**
```
1. Read memory/project_investment_philosophy.md   ← 排除原则、四层框架、目标产业、供需逻辑
2. Read memory/project_valuation_framework.md     ← PEG 阈值、低洼识别逻辑、选股标准
3. Read docs/analysis_lessons.md 最新条目         ← 避免重复犯同样的错
4. Run: git log --oneline -3                      ← 了解项目最近发生了什么变化
5. Read memory/auto/atoms_*.md                    ← 自动提取的原子事实（记忆系统补充）
```

**自动记忆提取系统（memory_auto）**

每次会话结束时，Stop hook 自动运行 `memory_auto.py`：
- 读取 history.jsonl 最近 50 条
- 用正则规则提取关键事实（排除、偏好、估值调整、工具使用等）
- 追加写入 `memory/auto/atoms_YYYY-MM-DD.md`（L1 原子事实）
- 生成 Mermaid 会话摘要写入 `memory/sessions/YYYY-MM-DD.md`（L0 历史）
- 同时更新对应 memory 文件（feedback_investment_filters.md 等）

**提取规则（L1 原子事实）：**
| 模式 | 目标文件 |
|------|---------|
| `排除*`、`不投*`、`不要*` | feedback_investment_filters.md |
| `PEG*阈值`、`估值*调整` | project_valuation_framework.md |
| `用*工具`、`不用*`、`改成*` | workflow.md |
| `偏好*`、`喜欢*`、`不要用*` | feedback.md |

**写代码类任务：**
```
Read memory/feedback.md                           ← 用户编码偏好、约定、禁止事项
```

> **记忆路径规则（每次生效）：** 项目记忆文件全部在 `d:\project\memory\`。系统 prompt 会自动注入 `C:\Users\Administrator\.claude\projects\d--project\memory\` 作为"Claude Code 自动记忆系统"路径，这是框架维护的路径，不是本项目的记忆路径。读写本项目记忆时，直接用 `d:\project\memory\xxx.md`，不要先尝试 C 盘路径。

**查看任务 / 继续上次工作：**
```
Read memory/project_tasks.md
```

---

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

1. **Never output price/valuation claims from memory.** Always run a live data script first. Training data ends 2025-08.
2. **Any statement about current price, PE, market cap, or "cheap/expensive" MUST be based on a live fetch.**
3. **PEG is the primary valuation metric.** `PEG < 0.8` = undervalued, `PEG 0.8-1.5` = fair, `PEG > 2.5` = overheated.
4. **Hard exclusions regardless of score:** precious metals, defense/military, pure commodities.
5. **周期股陷阱：** 周期顶部PE最低。存储/半导体要判断"结构性还是周期性"，不看PE绝对值。
6. **个股分析维度（自动化工具覆盖）：** 毛利率多年趋势、R&D占比、自由现金流、资本开支趋势、内威买卖、分析师预期。市占率/竞争格局/产业需求需临时搜索，不进自动化流程。
7. **数据来源优先级（强制执行顺序）：**
   - 第一步：跑脚本拿第一手财务+价格数据
     - A股个股 → `python scripts/growth_scanner_a.py --tickers 代码`（⚠️ 只读年报，不含季报）
     - 美股/港股个股 → `python scripts/growth_scanner.py --tickers TICKER`
     - 实时价格+52周 → `python scripts/price_context.py 301666.SZ`（位置参数，不用 --tickers）
   - 第二步：WebSearch 补充季报数据、业务背景、新闻、管理层表述、竞争格局
   - 禁止：直接从 WebSearch 新闻里读价格或年报财务数字作为分析依据
   - 例外①：新上市股票（上市<3个月）脚本年报数据为空，直接用 WebSearch，标注"新上市，脚本数据不足"
   - 例外②：个股有重大季报转折（扭亏/毛利率突变），必须 WebSearch 补季报，标注"数据来源：季报/新闻"

### Coding rules (enforced)

1. **验证优先于声称完成。** 改完代码必须用真实数据跑一次，看到输出才算完成，不能只读代码就说"应该可以"。
2. **不能 akshare + yfinance 同一进程。** 依赖冲突，必须分开脚本运行。
3. **所有文件 I/O 指定 encoding="utf-8"，所有 HTTP 请求设超时（默认30s），所有 API 调用包 try/except。**
4. **路径用正斜杠** `D:/project/data/`，不用反斜杠。Token/密钥从 stocks_config.py 读取，不硬编码。
5. **改完脚本必须检查：** 空数据会不会崩？API 挂掉会不会静默失败？变量名还准确吗？
6. **精简代码，不过度抽象。** 三行相似代码优于提前抽象。不加用不到的错误处理和兼容层。

### Token rules (enforced)

1. **回复长度匹配任务复杂度。** 简单问题直接回答，不加背景铺垫和总结尾巴。
2. **不重复输出已知内容。** 引用已有文件时说"参见 xxx"，不把内容复写一遍。
3. **代码改动只输出变更部分。** 大文件用注释占位 `# ... rest unchanged`，除非用户要求完整。
4. **工具调用能并行的就并行。** 不相互依赖的读文件/搜索操作同时发起，不串行等待。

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
- `scripts/growth_scanner.py` — US + HK growth scanner (yfinance). `--sector AI芯片`, `--describe NVDA`, `--industry "Semiconductors"`, `--sort peg`.
- `scripts/growth_scanner_a.py` — A-share growth scanner (Sina financials + yfinance price fallback). `--theme AI算力`, `--tickers 300308,300502`, `--sort roe`.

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


## 编码流程（Superpowers 精简版）

四个关键时刻调用四个技能，其余不搞复杂：

| 时机 | 调用 Skill | 一句话 |
|------|-----------|--------|
| 写新功能前 | `brainstorming` | 先想清楚需求再动手 |
| 写代码前 | `test-driven-development` | 先写测试再写实现 |
| 遇到 bug | `systematic-debugging` | 读 traceback → 定位根因 → 修根因 |
| 声称完成前 | `verification-before-completion` | 用真实数据跑一遍，看到输出才算 |

## Programming rules (bug prevention first)

### Encoding & text
- Identifiers, logic, output strings: English only. Comments: Chinese OK (for user readability).
- File I/O: always specify `encoding="utf-8"` explicitly. Never rely on system default.
- Git commit messages: Chinese OK. Code logic: English only.

### Paths & imports
- All file paths use forward slashes: `D:/project/data/xxx.csv`. Never `D:\project\data\xxx.csv`.
- Never hardcode paths. Use `D:/project/` as base, derive everything from `__file__` or config.
- Scripts in subdirectories: `sys.path.insert(0, 'D:/project')` before importing root configs.

### API & network
- Every HTTP request must have a timeout (default 30s). No hanging requests.
- API calls that can fail: wrap in try/except, log the error, return None or empty data. Never crash silently.
- Retry logic for critical fetches: 3 attempts, exponential backoff (1s, 2s, 4s).
- Before using API response data: check `if data is not None`, check expected keys exist.

### Data safety
- Never assume column names exist: use `.get()` on dicts, check `in` on DataFrames.
- Never assume data types: validate numeric columns before math operations.
- Never mutate input arguments. Return new objects.
- Never use mutable default arguments (`def f(x=[])`).

### After any script edit
- Run the script once with real data. Don't just read the code and claim it works.
- Check: does it still handle the empty-data case? The API-down case?
- Check: is there copy-pasted logic that should be a shared function?
- Check: are variable names still accurate after the change?
- Propose improvements → user confirms before refactoring.

### Debug checklist (when something breaks)
1. Read the full traceback. Don't guess.
2. Is it an encoding error? → check for Chinese characters in file.
3. Is it an import error? → check akshare/yfinance conflict, check sys.path.
4. Is it a network error? → check proxy (NO_PROXY vs VPN), check timeout.
5. Is it a data error? → print the raw API response, check structure.
6. Fix the root cause, not the symptom. Then verify with real data.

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

## Task tracking

Pending tasks are tracked in `memory/project_tasks.md`. When the user says "看任务", "继续任务", "做下一个", or "还有哪些没做", read that file first and pick up where we left off.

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
