#!/usr/bin/env python3
"""
Stop hook — 自动从会话历史中提取原子事实，写入 memory/auto/ 目录。

工作流程：
1. 读取 history.jsonl 最近 N 条（默认 50 条）
2. 用正则规则提取关键事实
3. 追加写入 memory/auto/atoms_YYYY-MM-DD.md（L1 原子事实）
4. 生成 Mermaid 会话摘要写入 memory/sessions/YYYY-MM-DD.md（L0）

不消耗 AI token，纯本地规则运行。
"""
import sys
import io
import json
import re
import os
from datetime import datetime
from pathlib import Path

# 路径配置
PROJECT_ROOT = Path("D:/project")
MEMORY_AUTO = PROJECT_ROOT / "memory" / "auto"
MEMORY_SESSIONS = PROJECT_ROOT / "memory" / "sessions"
import os
# Claude Code history file path (Cygwin format)
HISTORY_FILE = Path(os.environ.get(
    "CLAUDE_HISTORY",
    "C:/Users/Administrator/.claude/history.jsonl"
))

# 提取规则：模式 → 目标文件
EXTRACTION_RULES = [
    # 投资排除
    (r"排除[^\s，。！？]+", "feedback_investment_filters"),
    (r"不投[^\s，。！？]+", "feedback_investment_filters"),
    (r"不要[^\s，。！？]+", "feedback_investment_filters"),
    (r"排除\s*\*\s*(.+)", "feedback_investment_filters"),
    # 估值调整
    (r"PEG[^\s，。！？]{0,20}阈值", "project_valuation_framework"),
    (r"估值[^\s，。！？]{0,20}调整", "project_valuation_framework"),
    (r"PEG\s*[<>=]\s*\d+", "project_valuation_framework"),
    # 工具偏好
    (r"用[^\s，。！？]+工具", "workflow"),
    (r"不用[^\s，。！？]+", "workflow"),
    (r"改成[^\s，。！？]+", "workflow"),
    (r"改用[^\s，。！？]+", "workflow"),
    (r"工具[^\s，。！？]{0,10}换", "workflow"),
    # 用户偏好
    (r"偏好[^\s，。！？]+", "feedback"),
    (r"喜欢[^\s，。！？]+", "feedback"),
    (r"不要用[^\s，。！？]+", "feedback"),
    (r"不要用\s*(.+)", "feedback"),
    # 流程调整
    (r"分析[^\s，。！？]{0,10}流程", "workflow"),
    (r"流程[^\s，。！？]{0,10}改", "workflow"),
    # 记忆指令
    (r"记得\s*(.+)", None),  # 需要从上下文推断目标文件
    (r"记录\s*(.+)", None),
    (r"保存\s*(.+)", None),
]

# 标签列表（用于追踪哪些事实已被记录）
TAG_PATTERNS = [
    r"\[排除\]",
    r"\[估值\]",
    r"\[工具\]",
    r"\[偏好\]",
    r"\[流程\]",
    r"\[记忆\]",
]


def load_recent_history(n=50):
    """读取最近 N 条历史记录"""
    if not HISTORY_FILE.exists():
        return []

    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
        # 返回最后 n 条
        return lines[-n:]
    except Exception as e:
        print(f"[memory_auto] 读取历史失败: {e}", file=sys.stderr)
        return []


def extract_facts(history_lines):
    """从历史中提取原子事实"""
    facts = []
    for line in history_lines:
        try:
            entry = json.loads(line.strip())
            text = entry.get("display", "")
            if not text:
                continue

            # 跳过已标记的事实
            if any(re.search(tag, text) for tag in TAG_PATTERNS):
                continue

            # 应用提取规则
            for pattern, target_file in EXTRACTION_RULES:
                matches = re.findall(pattern, text)
                for match in matches:
                    if isinstance(match, tuple):
                        match = match[0] if match else ""
                    fact = match.strip()
                    if fact and len(fact) > 1:
                        facts.append((fact, target_file))
        except json.JSONDecodeError:
            continue

    return facts


def write_atom_fact(fact, target_file, date_str):
    """将原子事实写入对应文件"""
    if target_file is None:
        # 从上下文推断目标文件
        target_file = infer_target_file(fact)

    filepath = PROJECT_ROOT / "memory" / f"{target_file}.md"
    if not filepath.exists():
        return

    # 检查是否已存在相同事实（避免重复）
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            existing = f.read()
        if fact in existing:
            return  # 已存在，跳过
    except Exception:
        pass

    # 追加写入
    try:
        with open(filepath, "a", encoding="utf-8") as f:
            f.write(f"\n- [{date_str}] {fact}")
    except Exception as e:
        print(f"[memory_auto] 写入失败 {filepath}: {e}", file=sys.stderr)


def infer_target_file(fact):
    """从事实内容推断目标文件"""
    if any(k in fact for k in ["排除", "不投", "不要", "投资"]):
        return "feedback_investment_filters"
    elif any(k in fact for k in ["PEG", "估值", "阈值", "价格", "市值的"]):
        return "project_valuation_framework"
    elif any(k in fact for k in ["工具", "用", "改成", "改用", "流程"]):
        return "workflow"
    elif any(k in fact for k in ["偏好", "喜欢", "不要用"]):
        return "feedback"
    else:
        return "feedback"  # 默认


def generate_mermaid_summary(history_lines, date_str):
    """生成 Mermaid 格式的会话摘要"""
    # 统计基本信息
    total = len(history_lines)
    user_inputs = []
    assistant_outputs = []

    for line in history_lines:
        try:
            entry = json.loads(line.strip())
            text = entry.get("display", "")
            if not text:
                continue
            # 简单判断是用户输入还是助手回复
            if len(text) < 200 and ("?" in text or "怎么" in text or "为什么" in text or "？" in text):
                user_inputs.append(text[:100])
            else:
                assistant_outputs.append(text[:100])
        except json.JSONDecodeError:
            continue

    # 生成 Mermaid
    mermaid = f"""# Session Summary — {date_str}

## Overview
- Total messages: {total}
- User inputs: {len(user_inputs)}
- Session date: {date_str}

## Key Topics Discussed
```mermaid
graph TD
    S["Session: {date_str}"]
    S --> |"{min(total, 10)} messages"| H["History Snapshot"]
"""

    # 添加主题节点
    topics = []
    if any("股票" in line or "分析" in line for line in [str(u) for u in user_inputs]):
        topics.append("股票分析")
    if any("代码" in line or "脚本" in line for line in [str(u) for u in user_inputs]):
        topics.append("代码开发")
    if any("记忆" in line or "memory" in line.lower() for line in [str(u) for u in user_inputs]):
        topics.append("记忆系统")

    for i, topic in enumerate(topics, 1):
        mermaid += f"    H --> T{i}['{topic}']\n"

    mermaid += "```\n"
    mermaid += f"\n## Extracted Facts\n"
    mermaid += f"- Auto-extracted via memory_auto hook\n"
    mermaid += f"- See: memory/auto/atoms_{date_str}.md\n"

    return mermaid


def ensure_directories():
    """确保目录存在"""
    MEMORY_AUTO.mkdir(parents=True, exist_ok=True)
    MEMORY_SESSIONS.mkdir(parents=True, exist_ok=True)


def run():
    """主入口"""
    ensure_directories()

    date_str = datetime.now().strftime("%Y-%m-%d")
    history_lines = load_recent_history(n=50)

    if not history_lines:
        print("[memory_auto] 无历史记录，跳过", file=sys.stderr)
        return

    # 提取事实
    facts = extract_facts(history_lines)

    # 写入 L1 原子事实
    atoms_file = MEMORY_AUTO / f"atoms_{date_str}.md"
    try:
        with open(atoms_file, "a", encoding="utf-8") as f:
            for fact, target in facts:
                f.write(f"\n- [{date_str}] {fact}")
                # 同时写入对应的 memory 文件
                write_atom_fact(fact, target, date_str)
    except Exception as e:
        print(f"[memory_auto] 写入 atoms 失败: {e}", file=sys.stderr)

    # 生成 Mermaid 摘要
    mermaid = generate_mermaid_summary(history_lines, date_str)
    session_file = MEMORY_SESSIONS / f"{date_str}.md"
    try:
        with open(session_file, "w", encoding="utf-8") as f:
            f.write(mermaid)
    except Exception as e:
        print(f"[memory_auto] 写入 session summary 失败: {e}", file=sys.stderr)

    # 输出摘要（注入上下文）
    stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    stdout.write(f"\n[memory_auto] 提取完成: {len(facts)} 条事实 → memory/auto/\n")
    stdout.flush()


if __name__ == "__main__":
    run()