# 知行 KnowAct

个人知行系统 App —— **认知**（更新知识/思想/思维方式，纠正改掉不好的）+ **行为**（每日要做什么）。
slogan：帮助您提升认知，知行合一。

**架构：去中心化 / 本地优先**（需求 v1.1 架构红线）：无服务器、无账号、数据唯一源=本机 localStorage；
AI 以 BYOK 接入（OpenAI 兼容：Kimi Code / OpenAI / DeepSeek / GLM / 自定义端点），可换可关；
双端互通=JSON 导出导入；零遥测；断网可用。

## 权威文档（先读它们，本文只做入口）

| 事项 | 文档 |
|---|---|
| **需求规格 + 测试报告（唯一权威）** | `交接-测试报告与新需求-v0.2.md`（产品定义/页面结构/数据模型/口径/测试基线/待办） |
| 产品定义口径 | `../memory/zhixing_app.md`（认知/行为/计划三概念 + UI 规矩 + 命名规则） |
| 测试方法论与踩坑 | `../memory/zhixing_testing.md`（两层流程 + 11 条踩坑 + adb 速查） |

## 文件

| 路径 | 说明 |
|---|---|
| `index.html` | 全部应用（单文件：结构+样式+逻辑），当前 v0.2.3 |
| `android/` | 安卓壳（无 Gradle，`build.py` 复用 bitdge toolchain；MainActivity 含导出/导入 JS 桥） |
| `tests/test_logic.py` | L1 逻辑回归（Playwright 35 项断言，改 HTML 必跑） |
| `tests/smoke_android.sh` | L2 壳冒烟（安装+Monkey+崩溃检查，改壳层才跑） |
| `manifest.json` / `sw.js` / `assets/` | PWA 与品牌资源 |
| `ios/` | Capacitor iOS 工程（未同步 v0.2，见交接文档待办） |

## 环境依赖（本机已装好）

- Python `D:/project/.venv`（含 Playwright 1.60 + chromium）
- Node（`node --check` 验 JS 语法用，版本在 `C:/Users/Administrator/.workbuddy/binaries/node/versions/`）
- 安卓工具链：JDK17/SDK34 自动取自 `../bitdge/android/toolchain/`（build.py 自动定位）
- 模拟器：emulator-5554（雷电，注意预装应用弹窗会抢前台，见测试记忆 §二-4）

## 常用命令

```bash
# 构建 / 构建+安装
D:/project/.venv/Scripts/python.exe D:/project/zhixing/android/build.py [install]
# L1 逻辑回归（10 秒，输出 35/35 PASS 即过）
D:/project/.venv/Scripts/python.exe D:/project/zhixing/tests/test_logic.py
# L2 壳冒烟（40 秒，需模拟器在线）
bash D:/project/zhixing/tests/smoke_android.sh [--build]
```

## 当前状态（2026-12-24）

v0.2.3：3 Tab（今日=日课打卡+任务+待定 ｜ 认知=收件箱+认知条目 ｜ 校准=模式+里程碑+交易指标+AI周报+待定批量过）。
基线：L1 35/35 PASS + L2 SMOKE PASS。交接文档 §3.7 有待办（最高优先=文案重设计交 workbuddy）。

> ⚠ 文件锁：本目录代码 owner=**KimiCode**（看板 §2），改动前先查 mtime + 看板；UI 变更必须 workbuddy 先出设计稿。

<!-- 维护：KimiCode ｜ v0.2.3 ｜ 2026-12-24 -->
