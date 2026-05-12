---
name: tradingagents-research
description: Multi-agent equity research workflow inspired by TauricResearch/TradingAgents and paired with Longbridge data. Use when analyzing stocks, A-share/HK/US tickers, portfolios, valuations, earnings, technical indicators, news, sentiment, bull/bear debates, risk checks, investment memos, trading decisions, or when the user asks to use TradingAgents, Longbridge, stock research agents, multi-agent finance analysis, or the Notion Skill page links.
---

# TradingAgents Research

Use this skill to turn a stock question into a structured analyst workflow. Prefer it for investment research instead of a single-pass summary.

## Core Workflow

1. Identify the market, ticker, company name, date, and user objective.
2. Use available local project scripts first for A-share data when they fit the request.
3. Use the Longbridge skill or Longbridge CLI for live quotes, fundamentals, news, filings, portfolio, and market data when available.
4. Run the analysis through the TradingAgents role sequence:
   - Market/technical analyst
   - Fundamental analyst
   - News analyst
   - Sentiment analyst
   - Bull researcher
   - Bear researcher
   - Risk manager
   - Portfolio/trader decision maker
5. Produce a concise final decision with evidence, uncertainty, and next actions.

For detailed role prompts, data mapping, and report shape, read `references/workflow.md`.

## Data Order

For A-share work in `D:\project`, prefer the existing project modules:

- `stocks_config.py` for tracked stocks
- `stock_analysis.py` for financial metrics, valuation, and scoring
- `stock_hist_stable.py` or `stock_hist_multi_source.py` for daily price data
- `notion_sync.py` when the user asks to sync results to Notion

For US/HK/CN/SG/Crypto market data, use Longbridge when the task needs live or account-aware data. If Longbridge is unavailable, explain the gap and use local scripts or cited public sources where appropriate.

## Output Shape

Default to a compact investment memo:

- `Decision`: buy/hold/watch/avoid, confidence, time horizon
- `Evidence`: fundamentals, valuation, technicals, news/sentiment
- `Bull/Bear Debate`: strongest bull case and strongest bear case
- `Risks`: data gaps, catalysts, downside triggers
- `Next Actions`: concrete checks or actions

When the user wants implementation, update project scripts instead of only writing prose.

## Guardrails

- Do not present analysis as financial advice or certainty.
- Name stale or missing data explicitly.
- Browse or use live data for current prices, news, earnings dates, filings, and market-moving events.
- Keep unrelated refactors out of the stock project unless needed for the requested analysis.
