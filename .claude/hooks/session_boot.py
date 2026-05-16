#!/usr/bin/env python3
"""
UserPromptSubmit hook — 检测任务类型，注入记忆加载提示。
stdout 输出会作为上下文注入到 Claude 本次响应前。
"""
import sys
import io
import json

stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

try:
    data = json.loads(sys.stdin.read())
    prompt = data.get("prompt", "").lower()
except Exception:
    sys.exit(0)

is_stock = any(k in prompt for k in [
    "分析", "股票", "选股", "扫描", "赛道", "peg", "估值", "基本面",
    "研究", "买入", "入场", "加仓", "清仓", "建仓", "持有",
    "涨幅", "回调", "市值", "季报", "年报",
    "sector", "ticker", "industry", "earnings",
])
is_code = any(k in prompt for k in [
    "写代码", "脚本", "修改", "fix", "bug", "函数", "python",
    "import", "def ", "class ", "script", "改一下", "报错",
])
is_task = any(k in prompt for k in [
    "任务", "继续", "做下一个", "还有哪些", "待办", "task",
])

hints = []
if is_stock:
    # 股票分析优先级最高，命中则不叠加代码提示
    hints.append(
        "[股票分析] 响应前必须顺序执行:\n"
        "1. Read memory/project_investment_philosophy.md  (排除原则/四层框架/目标产业)\n"
        "2. Read memory/project_valuation_framework.md   (PEG阈值/选股标准/毛利率例外)\n"
        "3. Read docs/analysis_lessons.md offset=100     (读最新3个条目，跳过开头)\n"
        "4. Bash: git -C D:/project log --oneline -3\n"
        "5. Read memory/auto/atoms_*.md                   (自动提取的事实，补充上下文)"
    )
elif is_code:
    hints.append(
        "[记忆提示] 写代码任务 — 响应前请先读: memory/feedback.md"
    )
if is_task:
    hints.append(
        "[记忆提示] 任务管理 — 响应前请先读: memory/project_tasks.md"
    )

if hints:
    stdout.write("\n".join(hints) + "\n")
    stdout.flush()
