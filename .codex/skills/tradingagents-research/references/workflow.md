# TradingAgents Research Workflow

This reference adapts the TradingAgents idea to the user's local stock research setup.

## Role Sequence

### Market/Technical Analyst

Review price trend, volume, volatility, moving averages, RSI/MACD if available, support/resistance, and recent relative performance. For A shares, prefer local akshare-based history scripts before external sources.

### Fundamental Analyst

Review revenue, net profit, margins, ROE, debt ratio, cash flow, valuation, and report period. For A shares, use `stock_analysis.py` and Notion field names such as `Revenue_B`, `NetProfit_B`, `GrossMargin`, `NetMargin`, `ROE`, `DebtRatio`, `PE`, `PB`, and `Score`.

### News Analyst

Gather current company, sector, regulatory, earnings, and macro news. Use web browsing or Longbridge news when available. Separate confirmed news from inference.

### Sentiment Analyst

Check market tone, social/news sentiment, capital flow if available, analyst revisions, and crowding. Treat sentiment as a short-term factor, not a standalone decision.

### Bull Researcher

Write the strongest positive case using evidence: improving fundamentals, cheap valuation, catalysts, market structure, earnings quality, or policy support.

### Bear Researcher

Write the strongest negative case using evidence: weak quality, expensive valuation, deteriorating trend, leverage, accounting risk, poor liquidity, adverse policy, or missing data.

### Risk Manager

Identify scenario risk, data freshness risk, downside triggers, liquidity risk, concentration risk, and what would invalidate the thesis.

### Portfolio/Trader Decision Maker

Combine all roles into an actionable stance: buy, hold, watch, reduce, or avoid. Include confidence, horizon, entry/exit considerations when requested, and follow-up checks.

## Longbridge Pairing

Use the Longbridge skill for:

- Live quotes and market snapshots
- US/HK/CN/SG ticker lookup
- Portfolio/account queries
- Financial reports, company fundamentals, news, filings, capital flow, and institutional data when supported

If a task mentions Longbridge, live market data, holdings, account, quote, or portfolio, load the Longbridge skill first, then apply this workflow to synthesize the result.

## Local A-Share Pairing

Use local project files when the user is working in `D:\project`:

- `stocks_config.py`: stock list and Notion credentials
- `stock_analysis.py`: metrics and scoring
- `stock_data_akshare.py`: financial statement helpers
- `stock_hist_stable.py`: stable daily history fetch
- `stock_hist_multi_source.py`: cached multi-source history
- `notion_sync.py`: sync final metrics to Notion database

## Report Template

```text
Decision:
Key Evidence:
Technical View:
Fundamental View:
News/Sentiment:
Bull Case:
Bear Case:
Main Risks:
Data Gaps:
Next Actions:
```

Keep the report short unless the user asks for a full memo.
