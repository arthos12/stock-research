# 知行 KnowAct

个人知行系统 App —— 知（认知中枢：收件→消化→固化→升级）+ 行（日课/任务/周计划/校准）。

**架构：去中心化 / 本地优先**（需求 v1.1 架构红线）：
- 无服务器、无账号、无远端数据库；数据唯一源 = 本机 localStorage
- AI 以 BYOK 接入（自带 API Key，OpenAI 兼容协议：Kimi Code / OpenAI / DeepSeek / GLM / 自定义端点），可换可关，Key 只存本机
- 双端互通 = JSON 导出/导入（唯一方式）；零遥测；断网可用
- PWA：支持"添加到主屏幕"（需 http(s) 部署后）

## 文件

| 文件 | 说明 |
|---|---|
| `index.html` | 全部应用（单文件：结构+样式+逻辑） |
| `manifest.json` / `sw.js` | PWA 安装与离线缓存 |
| `assets/` | 知行品牌 SVG（design-zhixing-logo v1.1，直接用不重画）+ PNG 图标（180/192/512） |

## 本地预览

```bash
python -m http.server 8899 --directory D:/project/zhixing
# 打开 http://localhost:8899（手机装 iPhone 需部署到 http(s) 公网/局域网）
```

## 设计依据

- 需求：`docs/需求-知行App-v1.0.md` v1.1（去中心化）
- 视觉稿：`docs/design-zhixing-app.html` v1.1（29 屏）+ `docs/design-zhixing-logo.html`
- Token：Design System v2.1（`docs/design-system.html`）

## 验收

2026-12-23 v0.1：Playwright 390×844 全 Tab 点击 + 录入 + 设置 + 双主题，**0 pageerror**；localStorage 持久化实测通过（截图 `data/tmp/verify-zx-*.png`）。
- iOS 侧载链：Actions 构建无签名 IPA（macos runner）→ Sideloadly + 免费 Apple ID 安装
