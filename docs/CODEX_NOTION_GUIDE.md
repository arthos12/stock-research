# Codex → Notion 报告推送指南

## 用途

个股 TradingAgents 分析完成后，将结果写成 JSON 文件，运行此脚本自动推送到 Notion。

目标页面：**股票投研数据**  
`https://www.notion.so/35a608063a3b805c82c8e212fd1eb6a3`

## 推送命令

```bash
# 推送单个报告
python push_report_to_notion.py reports/NVDA.json

# 推送整个目录下所有 .json 文件
python push_report_to_notion.py reports/

# 推送到自定义页面
python push_report_to_notion.py report.json --page <page_id>
```

## 报告 JSON 格式

Codex 分析完毕后，将结果写成以下格式的 JSON 文件（路径建议：`D:\project\reports\TICKER.json`）：

```json
{
  "ticker":        "NVDA",
  "name":          "NVIDIA Corporation",
  "date":          "2026-05-08",
  "market":        "US",

  "decision":      "buy",
  "confidence":    "high",
  "time_horizon":  "6-12 months",

  "price":         875.0,
  "currency":      "USD",
  "forward_pe":    28.5,
  "peg":           0.82,
  "revenue_growth": 120.0,
  "gross_margin":  71.0,
  "market_cap":    "2.1T",

  "summary":       "核心结论一段话",
  "bull_case":     "看多逻辑",
  "bear_case":     "看空逻辑",
  "risks":         "风险与触发因素",
  "next_actions":  "后续跟踪事项",

  "agents": {
    "market_analyst":      "技术/市场分析内容",
    "fundamental_analyst": "基本面分析内容",
    "news_analyst":        "新闻分析内容",
    "sentiment_analyst":   "情绪分析内容",
    "bull_researcher":     "看多研究内容",
    "bear_researcher":     "看空研究内容",
    "risk_manager":        "风险管理内容",
    "decision_maker":      "最终决策推理"
  }
}
```

## 字段说明

| 字段 | 必填 | 说明 |
|------|------|------|
| ticker | ✅ | 股票代码，如 NVDA / 300308 / 0700.HK |
| decision | ✅ | buy / watch / hold / avoid |
| confidence | ✅ | high / medium / low |
| agents | ❌ | 各角色详细分析，会折叠显示，不填也可以 |
| 其他估值字段 | ❌ | 填了会展示在估值快照表中 |

## Notion 展示效果

每个报告在 Notion 中会生成：
1. **决策 Callout**（绿色=买入，黄色=观察，蓝色=持有，红色=回避）
2. **估值快照表**（价格/PE/PEG/增速/毛利率/市值）
3. **核心结论 / 多空辩论 / 风险 / 后续跟踪** 分节展示
4. **8角色完整分析**（可折叠 toggle，避免占据太多空间）

## A股代码处理

- `600519` → `600519.SS`（沪市自动加后缀）
- `300308` → `300308.SZ`（深市自动加后缀）
- `0700.HK` → 直接使用

注意：A股报告中 `currency` 填 `CNY`，`market` 填 `A`。
