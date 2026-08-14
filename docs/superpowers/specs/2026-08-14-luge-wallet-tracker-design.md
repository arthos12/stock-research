# 鲁哥地址链上监控 — 设计规格

## 目标

监控 BSC + ETH 链上地址 `0xd30903aa398fe2eb2391b6593be60695d50bd04b` 的 Meme/土狗交易活动，集成到投资仪表盘「机会」Tab。

---

## 架构

```
采集脚本  →  data/dashboard/luge_wallet.json  →  API 端点  →  前端 Tab
```

---

## 数据模型

`data/dashboard/luge_wallet.json`

```json
{
  "address": "0xd30903aa398fe2eb2391b6593be60695d50bd04b",
  "updated_at": "2026-08-14T...",
  "chains": {
    "BSC": {
      "txs": [
        {
          "hash": "0x...",
          "time": "2026-08-13 12:00:00",
          "type": "Swap",
          "token_in": {"symbol": "BNB", "amount": "0.1"},
          "token_out": {"symbol": "PEPE", "amount": "1000000"},
          "usd_value": 30.5,
          "gas_usd": 0.12,
          "explorer_url": "https://bscscan.com/tx/0x..."
        }
      ],
      "tokens": [
        {"symbol": "PEPE", "balance": "1000000", "usd_value": 0.05, "pnl_pct": -15.2}
      ],
      "total_pnl_pct": -8.3
    },
    "ETH": {
      "txs": [...],
      "tokens": [...],
      "total_pnl_pct": null
    }
  }
}
```

---

## 采集脚本

**路径**: `scripts/dashboard_wallet_tracker.py`

**数据源**:
- BSC: `https://api.bscscan.com/api` (需要 API Key，环境变量 `BSCSCAN_API_KEY`)
- ETH: `https://api.etherscan.com/api` (需要 API Key，环境变量 `ETHERSCAN_API_KEY`)
- 备选无 Key 端点（限流严重）

**逻辑**:
1. 调用 BSCScan `/api` 获取 `tokentx`（代币转移）和 `txlist`（普通转账）
2. 调用 Etherscan 同上
3. 解析交易，识别 Swap（通过 to 字段匹配 Router/PancakeSwap 等）
4. 估算 USD 值（用 BNB/ETH 价格从公开接口获取）
5. 计算持仓快照和 PnL（需要 token 合约的 transfer 事件累计）
6. 写入 `data/dashboard/luge_wallet.json`

**触发方式**: 被 `dashboard_server.py` 的 `/api/refresh` 调用

---

## API 端点

**新增** `scripts/dashboard_server.py`:

```
GET /api/wallet/luge
  → 返回完整的 luge_wallet.json（两个链的数据）

GET /api/wallet/luge/refresh
  → 触发采集脚本重新抓取（后台异步）
```

---

## 前端 Tab

**文件**: `docs/investment-dashboard.html`

- 新增 Tab: **机会**（加密货币）
- 子 Tab 切换: **BSC** / **ETH**
- 每个子 Tab 内容:
  - 交易列表卡片（时间、类型、代币、金额、USD 值、Gas）
  - 持仓代币列表（含 PnL%）
  - 点击 hash 跳转 BSCScan/Etherscan
- 数据来源: `GET /api/wallet/luge`
- 刷新: 跟随仪表盘统一刷新，或单独刷新按钮

---

## 实现顺序

1. 采集脚本 `dashboard_wallet_tracker.py`（先验证 API 可调通）
2. API 端点（`/api/wallet/luge` + `/refresh`）
3. 前端 Tab「机会」

---

## 依赖

- `requests` 库
- BSCScan / Etherscan API Key（环境变量）
- 无新增外部依赖

---

## 文件清单

| 文件 | 作用 |
|------|------|
| `scripts/dashboard_wallet_tracker.py` | 采集脚本 |
| `scripts/dashboard_server.py` | 新增 API 端点 |
| `data/dashboard/luge_wallet.json` | 数据存储 |
| `docs/investment-dashboard.html` | 前端 Tab |
