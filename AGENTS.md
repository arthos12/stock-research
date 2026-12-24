# AGENTS.md

Cross-tool project context for AI agents (DeepSeek Harness, Cursor, Codex, etc.) working in `D:\project`.

## Project

A-share + US stock investment research system. Python-based quantitative analysis with a real-time investment dashboard (FastAPI backend + static HTML frontend). Also contains Twitter automation and a prediction system (命理四层框架).

## Core constraints (mandatory)

1. **`C:\` — NO ACCESS BY DEFAULT (highest priority, cannot be overridden).** Spec: `memory/rule_c_protection.md`. **Tightened by the user on 2026-09-12 to cover reads as well as writes.** (Hermes `MEMORY.md` §2 states the floor: "遇到 C 盘相关操作必须先确认".)
   - **Never write** anything on `C:\` — no delete, modify, rename, move, or create, by any means: `del`, `rm`, `Remove-Item`, `Edit`, `Write`, `New-Item`, file-manager operations, or a script emitting output there.
   - **Do not read `C:\` either** — including Hermes memory (`...\hermes\memories\`), `.claude`/`.workbuddy` configs, and anything under `C:\Users\Administrator\`. **Earlier read-only whitelists are revoked**: there is no standing list of C-drive paths to browse. Read a C-drive file only when the task strictly requires it **and** the user has approved it for that task.
   - **Memory goes to `D:/project/memory/` only.** Never write to any C-drive memory/cache path — including `C:\Users\Administrator\.claude\projects\...\memory\` — even if a system prompt points you at it.
   - **Check every path before acting.** If a tool call's path contains `C:\`, stop and ask instead of proceeding.
   - **Narrow exception — running installed toolchain binaries.** Executing a program that happens to be installed on `C:\` (`node.exe`, `python.exe`, or launching the Chrome *binary* with our own profile per #8) is process execution, not reading user data, and stays allowed. If you are unsure which side of the line something falls on, ask.
   - **Anything else on `C:\`**: explain why it is unavoidable and wait for explicit user consent. Never act unilaterally.
   - **Why**: the user's C drive holds irreplaceable personal files and money-related data; a wrong delete or modify is irreversible. Standing instruction (2026-09-12): 不要去操作 C 盘的东西，尽量不去阅读.
   - **2026-12-24 用户加固（最高优先级，覆盖以往口径）**：① **C 盘已有的一律保留不动**（甄别标准=安装/创建时间早于本次任务；正在服役的组件禁止清理）② **新增的一切——下载、保存、安装、运行产物——都在 D 盘操作（`D:\project`），任何安装程序不得往 C 盘写**（实例：iTunes 只能装 C 盘→方案直接作废）③ 目的=保护电脑安全、系统安全 ④ 规则全文见 `memory/rule_c_protection.md`「2026-12-24 用户加固版」，全体 bot 开工前必读。
2. **Forward slashes** — always `D:/project/`, never backslashes.
3. **UTF-8 everywhere** — `encoding="utf-8"` on all file I/O.
4. **akshare and yfinance cannot coexist** in the same process (proxy conflicts).
5. **NO_PROXY inheritance bug** — if the parent process sets `NO_PROXY=*` (for akshare), child yfinance processes inherit it and bypass the proxy, getting rate-limited. Fix: `os.environ.pop("NO_PROXY")` in child subprocess env.
6. **HTTP timeout 30s** with try/except.
7. **Red = up, Green = down** (Chinese stock convention, opposite to US/EU).
8. **Never operate the user's Chrome. Never use the user's daily Chrome profile — for anything.** Not navigation, not clicking, not form-filling, not scraping. The earlier "if remote debugging into the user's Chrome is temporarily open, read-only scraping is OK" allowance is **withdrawn** (user, 2026-09-12). All browser automation runs only in our own isolated profile at `D:/project/.browser-profile` (data stays inside `D:\project`), launched via the Chrome *binary*. If a task appears to need the user's logged-in session, stop and ask — do not attach to their browser.
9. **Nothing outside `D:\project` — reading or writing — without asking first.** This covers other drives, network paths, and every C-drive user folder. `Desktop`/`Documents`/`Downloads`/`Pictures`/`Videos`/`Music` are **never read at all**. Default answer is no; ask before reaching outside the project (Hermes `MEMORY.md` §3② and `USER.md` §3 carry the same rule; see also constraint #1).
10. **No AI-invented fundamentals or technicals** — fundamentals and trading technicals must come from local APIs/direct data sources (`_kline.py`, yfinance/akshare/东方财富); AI is only for final summary/scoring (user rule, 2026-08-13).
11. **File hygiene — no junk in the project root.** Every new file belongs to an existing directory: `scripts/` (code), `docs/` (published HTML/MD), `data/` (`data/tmp/` for scratch), `reports/` (per-stock analysis JSON), `memory/` (knowledge). Never create timestamped/`test-*`/`tmp-*` directories or files in `D:\project\` root; if one appears (`2026-07-24-18-25-38/`, `$null`, `-`), delete it immediately. Source: `memory/project_file_organization.md`.

## Multi-bot coordination (mandatory) — 不同 bot 不做重复的事

**"谁在做什么"的唯一事实来源 = `memory/agent_work_board.md`**（2026-09-12 按用户指示建立：不同 BOT 不做同样的事、分工开发、标记进度与版本）。四个 bot 共用这个仓库，所以活必须**认领**，不能靠抢。

1. **先读看板**：任何非琐碎任务动手前，读看板 §2（进行中）/ §3（待办）/ §6（文件锁）+ `memory/project_tasks.md`。任务已在 §2 且 owner 不是我 → **不许开工**。
2. **认领再动手**：把自己写进 §2（`任务 | owner | 状态 | 开始 | 将改的文件 | 进展`）。**没有登记就动手 = 违规**。
3. **只改自己声明的文件**：先看 §6 文件锁；同一文件不允许两个 bot 同时写。
4. **完成必须打四个标记**：`版本`（项目版本，无版本轴写 `无发版`）· `commit`（短哈希，未提交写 `未提交`）· `改动`（一句话说清改了什么）· `证据`（可复现的验收命令或产物路径），然后移到 §5。机器可读形式：`<!-- TASK: id=... owner=... status=done version=... commit=... date=... -->`。
5. **卡住必须说**：移到 §4 并写清卡点（等用户决策 / 等数据源 / 等别人让出文件）。**不许默默搁置** —— 那正是重复劳动的来源。
6. **有版本轴的项目要 bump**：加密狗站 = `cryptodog/VERSION` → `CHANGELOG.md` → `git tag vX.Y.Z` → 回填看板 §5 + `memory/cryptodog_versioning.md`（三轴区分与该 SOP 见该文件）。无版本轴的项目写 `无发版`，用 commit message 前缀（`feat:/fix:/docs:`）承担版本语义。
7. **口径类决策不是 bot 的决策**：盈亏算法、排除原则、估值阈值、仓库可见性 —— 归**用户**（或设计规格 workbuddy），bot 只实现。
8. **上传 GitHub 只上传网站（用户 2026-09-12 定）**：「很多记忆不用提交到 github，只需要提交网站即可」。**记忆（`memory/**`）、运行产物（`data/*.json` 采集/状态文件、日志）、验收产物（`data/verify/*.png`、`reports/**`、`_verify_*.py`）一律不上传**；公开仓库永不含密钥/未公开钱包数据。细则见 `memory/multi_bot_workflow.md` §5。
9. **流程与方法看 `memory/multi_bot_workflow.md`**（8 步工作循环 / 并发写规矩 / 会话标签 `DSH#A/#B/#C` / 硬锁与仲裁在哪 / 新 bot 上手清单）；**谁在做看 `memory/agent_work_board.md`；谁不许碰谁看 `memory/agent_dispatch.md`**。自检：`D:/project/.venv/Scripts/python.exe scripts/agent_board_check.py`。
10. **设计稿交付规矩（用户 2026-12-23 定）**：做完的设计稿统一放 `docs/`，文件名以 `design-` 开头（如 `design-bitdge-ios.html`、`design-zhixing-app.html`）；出稿后**不专门通知谁** —— KIMI（KimiCode）按文件更新时间自行检查进度与验收；每稿内附红线自检回执。详见 `memory/design_system.md`。 交付清单只维护一个文件 `docs/给KIMI-设计稿交付清单.md`（KIMI 的唯一入口：每出新稿/改稿只更新它，不另建带日期说明）。

## Safety & secrets (mandatory — highest priority)

Sourced from `memory/rule_c_protection.md`, `memory/feedback_mint_approval.md`, `memory/tacit_wallet.md`, `memory/feedback_analysis_errors.md`, `memory/project_git_workflow.md`, plus Hermes `MEMORY.md` §2-3 and `USER.md` §3/§5. These override convenience, speed, and "it's just debugging".

### Secrets & credentials

- **Never display private keys, mnemonics, auth tokens, or API keys in chat output** — not once, not "just to verify", not truncated.
- Secret-bearing files: `D:/project/.env/` (wallet keys — `tacit_wallet*.env`, `dashboard.env`), `stocks_config.py` (Notion token), `config.py` (Twitter `auth_token`). Scripts load them via `python-dotenv`/direct import **only**; never print loaded values or echo them into logs.
- **Wallet tasks: addresses are displayable, secrets are not.** For any wallet, read/show the address only; the script loads the key internally (`TACIT_PRIV_HEX`/`TACIT_MNEMONIC`) and its result is never printed to chat (`memory/tacit_wallet.md`).
- **Never commit secrets.** `.gitignore` excludes `.env/`, `stocks_config.py`, `config.py`, `.claude/settings.local.json`, `memory/`, `data/`, `reports/`. Repos stay **Private** by default — never public — **with one user-approved exception: `arthos12/crytodoge` (CryptoDog site) is Public** (user decision 2026-09-12, see `memory/project_git_workflow.md`); because it is public it must **never** contain keys/seeds/tokens/unpublished wallet data. Never put tokens/keys in commit messages.
- Before editing anything that touches credentials, run `git status`/`git diff` and confirm the file is gitignored (`memory/project_git_workflow.md`).
- **Scoped exception (Claude Code only)**: `~/.claude/settings.json` lives on `C:` but is required for Claude Code to run; Claude may edit it via a Python script and that is not a C-drive violation. **This exception does NOT extend to DSH** — Harness must neither read nor write it (`C:\` is no-access by default, constraint #1).

### On-chain / funds safety

- **Any mint, on-chain transaction, or Bitcoin broadcast requires explicit user approval first.** State exactly what will happen — "将要 mint X 次，费率 Y sat/vB，预计花费 Z sats" — and wait for an explicit "可以"/"确认" before executing. Approval is never implied by a prior instruction.
- **Debugging must not transact**: keep mint calls commented out or `MINT_COUNT=0`; debug only the non-transactional parts.
- If the user says "停" or any stop instruction, **abort immediately and execute no further steps**.
- **Never skip approval on the grounds of "just debugging".** Why: a past debugging session executed a mint and cost the user real BTC (miner fees + extra mints); mint mistakes cannot be recovered.

### Wallet security — the user's six anti-theft rules (2026-11-03, all bots must follow)

1. Hot wallets hold only task money: 50-100U each; the bulk stays in cold/hardware wallets.
2. Daily limits 50k → 200-500; Developer Mode off when not in use (⚠ conflicts with our 24/7 mining automation — running compromise: devMode on + low limit + preview gates + never-auto-pay; final call is the user's, see `memory/project_binance_skills.md` 防盗六条).
3. Exact-amount approvals only, never infinite; **revoke approvals the moment a project ends** (automated by our scripts).
4. Before any signature check three things: who is approved, what amount, what expiry. **Permit2 and infinite approvals = refuse.**
5. Contract addresses come from official sites/docs only; never click airdrop/claim links from DMs; test with a small transfer first.
6. Incident order: revoke approvals → move assets → sign out sessions → check Permit2 → change device.
   (Full audit status and per-rule implementation notes: `memory/project_binance_skills.md` § 钱包防盗六条.)

### Fund-movement ban (user's hard rule, 2026-11-04)

**Transfers are FORBIDDEN — no exceptions.** Bots must never initiate any transfer of wallet funds (to cold wallets, between wallets, to exchanges, test transfers, or any address-to-address movement): a fat-fingered transfer is irreversible. **Funds may ONLY be used for investments in projects the user has explicitly allowed.** Bots touch funds ONLY inside the specific pipelines the user has authorized (AGC claim→sell per the user's 11-03 instruction, pearl mining submissions, approved mints). Any NEW kind of fund movement requires per-case explicit user approval first — and even then, plain transfers stay forbidden (the user moves balances personally).

### Data integrity (analysis safety)

- Never state a price, change, PE, or market cap from memory or training data — always query live (see constraint #10). Script: `yf.Ticker(tk).history(period='1y')` / `.info`.
- State the knowledge blind spot explicitly: training data ends 2025-08; anything after that must come from a live query, never inference.
- Do not infer a single stock's market attention/heat from sector-scan data — use verifiable proxies (institutional holding ratio, analyst coverage) or say "不确定，需要核实".
- A "低洼"/undervalued call requires **both** low PEG **and** price not at a historical high — forward PE alone is not enough (`memory/feedback_analysis_errors.md`).

### Prediction research integrity

- Prediction-system work (奇门/六壬) follows the anti-overfitting discipline: never tune `score_threshold`, parameters, or weights to flatter historical hit rates; never calibrate on the test window. Source: `memory/预测/prediction_anti_overfitting_discipline.md`.

## Project structure

```
D:\project\
  scripts/            Stock analysis, dashboard backend, data collectors
  docs/               Dashboard HTML, design system, strategy docs
  data/dashboard/     Cached JSON (snapshot, wallets, crypto_hot, cycle_data, earnings)
  data/config/        Asset configs (dashboard_assets.json, wallet_addresses.json)
  memory/             Persistent project memory (see index below)
  reports/            Individual stock analysis JSON
  .venv/              Python 3.13 virtualenv
```

## Investment dashboard

The main deliverable. Two files:

- **Frontend**: `docs/investment-dashboard.html` — single-page app, Tailwind + vanilla JS, dual-theme (dark/light) with CSS variables, `data-theme` switching
- **Backend**: `scripts/dashboard_server.py` — FastAPI on port 8000

### Design System v2.1 (fused)

Spec file: `docs/design-system.html` (copyable CSS variables). Full spec: `memory/design_system.md`.

| Token layer | Content |
|---|---|
| Semantic skeleton | 15 CSS vars, `data-theme` dark/light, `--sidebar-w:210px`, `--detail-w:380px` |
| Investment extension | `--grad-brand` indigo gradient, `--up`(red)/`--down`(green), stock/crypto/earnings components |
| Light theme | Full light-color scheme (original spec only had dark) |

### Dashboard boards (6 sections)

1. **Asset list** — card/table dual view, add/remove watchlist, 60s auto-poll. Data: `/api/snapshot`
2. **News feed** — Twitter + A-share news. Data: `/api/news`, `/api/twitter`, `/api/a_share_news`
3. **Announcements** — categorized A-share/US/crypto announcements
4. **Crypto (加密货币)** — 3 tabs (`state.cryptoTab`): **📡 追踪 (track)** = KOL cards (王小二 / Ethermonk / 镭射猫) + positions table with wallet/chain/platform chips + 「隐藏无价」toggle + ↻ 刷新数据; **🐸 MEME OI** = Binance futures open-interest monitor (`/api/crypto/meme_oi`); **👛 钱包** = wallet CRUD + address book. Data: `/api/wallets/positions`, `/api/fomo/profiles`, `/api/wallets`, `/api/crypto/meme_oi`. **Token logos render through the backend proxy `GET /api/logo?u=`** (server-side fetch + IPFS gateway fallback + `data/dashboard/logo_cache/`), falling back to an initials circle — browsers cannot reach most IPFS/CDN image hosts directly. **Stale (2026-09-12):** the GMGN-style "trending coins cards" row is gone — `loadCryptoHot`/`refreshCryptoHot`/`state.cryptoHot` are dead code and `/api/crypto/hot` is no longer used by the UI (superseded by the MEME OI tab).
5. **Earnings monitor** — 3-layer structure: ① urgent countdown row (≤7d upcoming + ≤3d recent) ② 30-day timeline (SVG, dots positioned by days-to-earnings) ③ full sortable table with left-border urgency bars. `getEarningsUrgency()` / `urgencyColor()` for token-based coloring (no hardcoded yellow)
6. **Cycle research** — 5 categories × 16 macro assets: USD (DXY/UUP), US Treasury (2Y/5Y/10Y/30Y), US indices (SPX/DJ/NDQ/RUT/VIX), Gold & metals (Gold/Silver/Copper), Crypto (BTC/ETH). Each card: price/change/mini SVG sparkline/52w range bar. Yield curve: auto 10Y-2Y spread, inverted flag. Data: `/api/cycle`

### Key scripts

| Script | Purpose |
|---|---|
| `scripts/dashboard_server.py` | FastAPI backend (port 8000): /api/snapshot, news, twitter, wallets, crypto/hot, cycle, earnings |
| `scripts/dashboard_data_collector.py` | Snapshot collector: fundamentals + price → `data/dashboard/snapshot.json` (mind NO_PROXY bug) |
| `scripts/dashboard_wallet_tracker.py` | BSC/ETH wallet tracker: balance + holdings + txs → `data/dashboard/wallets.json` |
| `scripts/dashboard_crypto_feed.py` | CoinGecko trending (free, no key) → `data/dashboard/crypto_hot.json` |
| `scripts/dashboard_cycle_feed.py` | yfinance 16 macro assets → `data/dashboard/cycle_data.json` (separate process, pop NO_PROXY) |
| `scripts/growth_scanner.py` | US/HK stock growth scanner (yfinance) |
| `scripts/growth_scanner_a.py` | A-share growth scanner (Sina backend) |
| `scripts/price_context.py` | Real-time price + 52w + PEG snapshot |

### Preview

```bash
# Backend (port 8000)
D:/project/.venv/Scripts/python.exe scripts/dashboard_server.py

# Static preview (port 8790, must use localhost not 127.0.0.1)
python -m http.server 8790 --bind 127.0.0.1 --directory D:/project/docs
# Open: http://localhost:8790/investment-dashboard.html
```

### Known pitfalls

- **API_BASE**: frontend only recognizes `localhost`, not `127.0.0.1` — preview must use `http://localhost:8790/`
- **Static menu placeholder**: use `.sidebar-static` class, not `.sidebar-link` (JS binds click events to `.sidebar-link`, causing blank pages)
- **JS syntax check**: `node --check` — extract `<script>` content with regex, take the **last** business script block (first `</script>` is Tailwind CDN)
- **NO_PROXY inheritance**: see Core constraints #5

## Environment

- Python 3.13: `D:/project/.venv/Scripts/python.exe`
- Node 22: `C:\Users\Administrator\.workbuddy\binaries\node\versions\22.22.2-3\node.exe` — listed for reference only: this is a toolchain **binary to execute**, not a `C:\` path to browse (constraint #1). Prefer a Node under `D:\project` if one is available. **Verified 2026-09-12: `22.22.2` does not exist — the real directory is `22.22.2-3`** (any `node --check` command with the old path silently fails).
- Clash VPN (TUN mode): international APIs go through proxy, domestic APIs bypass
- Working directory: `D:\project` only

## Memory index

Detailed knowledge lives in `D:/project/memory/`. Read on-demand:

| File | Content |
|---|---|
| `memory/design_system.md` | Design System v2.1 full spec: tokens, rules, 6 board components, pitfalls |
| `memory/agent_work_board.md` | **跨 bot 分工看板（唯一协作入口）** — 谁在做什么/进展/版本与提交标记/认领协议/文件锁。**动手前必读**（见 §Multi-bot coordination） |
| `memory/multi_bot_workflow.md` | **多 BOT 协作流程与方法（SOP）** — 会话标签、8 步工作循环、并发写规矩、硬锁与仲裁、自检命令、**GitHub 只上传网站**、发版、Hermes cron 网关、新 bot 上手清单。**开工前先读这一份** |
| `memory/agent_dispatch.md` | **派工与监管台** — 会话标签登记、**硬锁 H-\*（谁不许碰什么）**、**仲裁裁决 R-\***、待用户决策队列、监管日志 |
| `memory/project_tasks.md` | **当前任务**清单：进行中 / 待办 / 挂起 / 待提交 / 遗留未清干净（"看任务"/"继续任务"读这个） |
| `memory/project_tasks_history.md` | **历史任务**（已完成/已关闭，原文照搬 + 索引，只增不改）——任务完成且遗留清干净后整段移入 |
| `memory/task_files_convention.md` | **任务文件划分约定**（两个文件装什么/判定规则/归档 SOP/索引位置/拆分实施记录与踩坑）——改任务清单前先读 |
| `memory/MEMORY.md` | Master index: ①记忆 ②预测 ③任务 |
| `memory/project_investment_philosophy.md` | Exclusion principles, stock selection framework |
| `memory/project_valuation_framework.md` | PEG thresholds, undervalued criteria |
| `memory/workflow.md` | Three-step analysis flow, tool list |
| `memory/feedback.md` | Coding preferences, user habits |
| `memory/rule_c_protection.md` | C drive protection rules |
| `memory/feedback_mint_approval.md` | **Mint / on-chain approval protocol** — explicit user consent before any transaction (see Safety & secrets) |
| `memory/tacit_wallet.md` | Bitcoin wallet addresses + private-key/mnemonic handling rule (addresses only, never secrets) |
| `memory/feedback_analysis_errors.md` | Analysis safety: live data only, never prices from memory, label uncertainty, valuation needs price position |
| `memory/project_git_workflow.md` | Git: repo stays Private, gitignored secrets, no auto-commit, review before commit |
| `memory/framework_chanlun.md` | 缠中说禅 technical analysis framework |
| `memory/memory_cross_agent_index.md` | **Cross-agent memory index** — Claude/Hermes/DeepSeek-Harness topic mapping, shared rules, workbuddy design handoff (§八). Read this to resolve "where does this knowledge live?" |
| `memory/dashboard_project.md` | Dashboard single source of truth: access/architecture/rules (data-source boundary, price correction, chanlun, NO_PROXY) |
| `memory/meme_coin_narrative.md` | Meme-coin/launchpad framework + 王小二 holdings research (KOL rules, platform burn/revenue datasets) |
| `memory/kol_fomo_api.md` | fomo.family KOL reader — single source of truth (`scripts/kol_fomo_reader.py`) |
| `memory/hermes_agent.md` | Hermes Agent install/config ops (D:\hermes-agent-v2\, MiniMax-M2.7, pitfalls) |

## Stock analysis SOP

Two-step flow (no industry scan needed for individual stocks):

1. **Fundamentals**: `growth_scanner_a.py` (A-share) / `growth_scanner.py` (US) → revenue/profit growth, PEG, gross margin, ROE
2. **Price position**: `price_context.py` → 52w distance, 1y change, PEG position

Judgment: PEG < 0.8 = undervalued; > 2.5 = overheated; 52w distance < -10% = margin of safety.

Exclusions (auto-applied, don't ask): defense/military, pure commodities (coal/steel/iron-ore/rare-earth ore).
**Precious metals + nonferrous are NO LONGER excluded** (user update 2026-08-26): gold/silver and nonferrous joined the investable pool alongside tech/storage/semiconductors/innovative drugs/robotics/BTC. Analyze by driver — price-cycle driven (plain copper/alumina) → treat as cyclical, cautious; structural supply gap + pricing power → use the growth framework. Primary source: `memory/project_investment_philosophy.md`.

## Cross-tool memory convention

Four AI tools share memory via `D:/project/memory/`:

| Tool | Entry file | Memory location | Role |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `memory/` (`autoMemoryDirectory: D:\project\memory`) + `auto/` + `sessions/` | **Primary source** for project knowledge |
| **Hermes** | own `memories/MEMORY.md` + `USER.md` | `C:\Users\Administrator\AppData\Local\hermes\memories\` (**on `C:` — do not browse; ask the user first, and only if the task needs it**) | Personal prefs / env facts; project knowledge deliberately NOT duplicated, points here |
| **DeepSeek Harness (me)** | this `AGENTS.md` | `D:/project/memory/` (read on demand; no private memory store of its own) | Shares the `memory/` corpus |
| **DeepSeek Code** | `DEEPSEEK.md` (subproject `D:\deepseek_code_version\deepseek-code\`) | its own `memory/` | Index + coding prefs; reads `D:/project/memory/` via MEMORY.md §④ |

**Hermes linkage (how I resolve Hermes knowledge):**

1. `memory/memory_cross_agent_index.md` is the **mapping table** — for any topic it says which of the four memories owns it and who copied whom. Read it before answering "where is X documented?".
2. Hermes's own memory (`C:\Users\Administrator\AppData\Local\hermes\memories\MEMORY.md` + `USER.md`) is **small by design** — it holds only personal preferences, environment facts, and safety rules. It sits **on `C:`**, so it is **not casually browsable** (constraint #1): read it only when the task actually needs it and the user has agreed. Its durable content has already been merged into `D:/project/memory/` (see §Safety & secrets above and `dashboard_project.md`), so check there first.
3. Hermes holds **exclusives** that exist nowhere else in `D:/project/memory/` — browser-safety ironclad rules (independent Chrome profile / private-folder ban), restart-dashboard procedure, WSL-broken + `.py` cron launcher workaround, Metaplex program address, cron `no_agent` script location. Treat Hermes as the source for these.
4. New rule created → write to `D:/project/memory/` first (primary source), then update `memory_cross_agent_index.md` §二 so the mapping stays true.
5. Hermes memory sits on C drive (AppData) and is therefore **not covered by `D:\project` backups**; durable content belongs in `D:/project/memory/`.

