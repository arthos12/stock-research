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

# 个股分析 SOP 触发词
is_stock = any(k in prompt for k in [
    "分析", "股票", "选股", "扫描", "赛道", "peg", "估值", "基本面",
    "研究", "买入", "入场", "加仓", "清仓", "建仓", "持有",
    "涨幅", "回调", "市值", "季报", "年报",
    "sector", "ticker", "industry", "earnings",
    "怎么样", "看看", "这只",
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
    # 个股分析 vs 产业扫描，根据上下文判断
    if any(k in prompt for k in ["怎么样", "看看", "这只", "分析"]):
        hints.append(
            "[个股分析 SOP] 两步：\n"
            "1. 财务分析 → growth_scanner_a.py --tickers 代码\n"
            "2. 价格位置 → price_context.py 代码.SZ\n"
            "不需要产业扫描"
        )
    else:
        hints.append(
            "[产业扫描 SOP] 三步：\n"
            "1. 宏观扫描 → industry_scanner.py / us_sector_scanner.py\n"
            "2. 业绩筛选 → growth_scanner.py --sector XXX\n"
            "3. 价格位置 → price_context.py"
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