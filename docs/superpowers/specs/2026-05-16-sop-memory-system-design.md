# SOP 分级记忆系统设计

**日期**: 2026-05-16
**状态**: 已批准

---

## 核心思路

记忆分两类：
1. **SOP（执行流程）** — 什么时候做、怎么做，触发时自动加载
2. **知识文件（背景知识）** — SOP 执行时引用的信息，不单独触发

不再是一次性加载所有记忆，按任务类型按需加载。

---

## CLAUDE.md 结构

```
CLAUDE.md
├── 通用规则（C盘保护等，所有任务都生效）
│
├── 记忆更新SOP（触发：更新记忆/记住/记录）
│   → 何时写、写到哪、确认机制
│
├── 写代码SOP（触发：写代码/修改/脚本/报错/bug）
│   → Skill(systematic-debugging) + Skill(test-driven-development)
│   → 编码规范（引用 feedback.md）
│
└── 投资分析SOP（触发：分析/选股/扫描/估值）
    → 三步流程（引用 philosophy.md + valuation_framework.md）
    → 排除规则自动应用
```

---

## 三套 SOP

### 1. 记忆更新 SOP

**触发**: "更新记忆"、"记住"、"记录"、"记一下"

**规则**:
- 发现新规律/踩坑 → 立即写，不等会话结束
- 用户纠正 → 立即写

**写到哪里**:
| 触发 | 目标文件 |
|------|---------|
| 编码偏好/新坑 | `memory/feedback.md` |
| 投资判断/排除原则 | `memory/project_investment_philosophy.md` |
| 估值调整/PEG阈值 | `memory/project_valuation_framework.md` |
| 流程变化/工具能力 | `memory/workflow.md` |
| SOP需优化 | 本文件（CLAUDE.md） |

**确认机制**:
- 新规则写入后 → 提示用户确认
- 确认后标记为 "已激活" → 下次自动执行

---

### 2. 写代码 SOP

**触发**: "写代码"、"修改"、"脚本"、"报错"、"bug"

**流程**:
1. 理解上下文 → Skill(systematic-debugging)（如已有 bug）
2. 写测试 → Skill(test-driven-development)
3. 实现代码
4. 验证 → Skill(verification-before-completion)

**编码规范**:
- 路径用正斜杠：`D:/project/`
- 文件 I/O 指定 `encoding="utf-8"`
- API 超时 30s，try/except 包住
- 不混用 akshare + yfinance
- 改完用真实数据验证

---

### 3. 投资分析 SOP

**触发**: "分析"、"选股"、"扫描"、"估值"、"赛道"

**三步流程**:
```
Step 1: 产业扫描
  → 加载：memory/project_investment_philosophy.md（排除原则）
  → 工具：industry_scanner.py / us_sector_scanner.py
  → 执行：过滤贵金属/军工，识别结构性成长

Step 2: 增长筛选
  → 加载：memory/project_valuation_framework.md（PEG阈值）
  → 工具：growth_scanner.py / growth_scanner_a.py
  → 执行：按 PEG/增速/毛利排名

Step 3: 价格位置
  → 工具：price_context.py
  → 执行：PEG<0.8 + 股价不在历史高点 = 低洼
```

**排除规则（自动执行）**:
- 贵金属/国防军工 → 一律排除，不问
- PEG > 2.5 → 过热跳过

**数据优先级**:
1. 脚本（growth_scanner.py / growth_scanner_a.py）
2. WebSearch 补充
3. 禁止从训练数据读价格

---

## 知识文件（不单独触发，按需引用）

| 文件 | 作用 | 何时被引用 |
|------|------|-----------|
| `project_investment_philosophy.md` | 排除原则/选股框架 | 投资分析SOP |
| `project_valuation_framework.md` | PEG阈值/低洼标准 | 投资分析SOP |
| `workflow.md` | 三步流程/工具清单 | 投资分析SOP |
| `feedback.md` | 编码偏好/用户习惯 | 写代码SOP |

---

## Hook 机制

### session_boot.py（UserPromptSubmit）

根据任务类型注入对应 SOP 提示：
- 检测到"分析/选股/扫描/估值" → 加载投资分析SOP
- 检测到"写代码/修改/脚本/bug" → 加载写代码SOP
- 检测到"更新记忆/记住/记录" → 加载记忆更新SOP

### memory_check.py（Stop）

检测文件改动 → 提示是否需要更新记忆

### memory_auto.py（Stop）

自动提取会话中的原子事实 → 追加到 memory/auto/

---

## 确认机制

规则写入后需要用户确认才激活：
- 写入时提示："这条规则已确认/未确认"
- 未确认的规则只提示，不自动执行
- 确认后标记：

```markdown
---
confirmed: true
confirmed_by: user
confirmed_date: 2026-05-16
---
```

---

## 不做的部分

- LLM 自动提取（耗 token，先用规则）
- Mermaid 上下文压缩（等基础跑稳再加）
- L2/L3 自动生成