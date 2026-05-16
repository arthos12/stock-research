#!/usr/bin/env python3
"""
UserPromptSubmit hook — 检测任务类型，注入对应 SOP 提示。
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

# 投资分析 SOP 触发词
is_stock = any(k in prompt for k in [
    "分析", "股票", "选股", "扫描", "赛道", "peg", "估值", "基本面",
    "研究", "买入", "入场", "加仓", "清仓", "建仓", "持有",
    "涨幅", "回调", "市值", "季报", "年报",
    "sector", "ticker", "industry", "earnings",
])

# 写代码 SOP 触发词
is_code = any(k in prompt for k in [
    "写代码", "脚本", "修改", "fix", "bug", "函数", "python",
    "import", "def ", "class ", "script", "改一下", "报错",
])

# 记忆更新 SOP 触发词
is_memory = any(k in prompt for k in [
    "更新记忆", "记住", "记录", "记一下", "存一下", "记忆",
])

# 任务追踪触发词
is_task = any(k in prompt for k in [
    "任务", "继续", "做下一个", "还有哪些", "待办", "task",
])

hints = []

if is_stock:
    hints.append(
        "[投资分析 SOP] 三步流程：\n"
        "1. 产业扫描（排除贵金属/军工）→ 识别结构性成长赛道\n"
        "2. 增长筛选（PEG/增速/毛利排名）\n"
        "3. 价格位置（PEG<0.8 + 不在历史高点 = 低洼）\n"
        "数据来源：脚本 > WebSearch > 禁止从训练数据读价格"
    )
elif is_code:
    hints.append(
        "[写代码 SOP] Skill(systematic-debugging) 分析问题 → "
        "Skill(test-driven-development) 写测试 → 验证"
    )
elif is_memory:
    hints.append(
        "[记忆更新 SOP] 触发时：立即写，不等会话结束\n"
        "写什么：①具体是什么 ②为什么 ③如何执行\n"
        "确认后标记 confirmed:true，下次自动执行"
    )

if is_task:
    hints.append("[任务管理] Read memory/project_tasks.md")

if hints:
    stdout.write("\n".join(hints) + "\n")
    stdout.flush()