#!/usr/bin/env python3
"""
Codex 个股分析报告 → Notion 推送脚本

用法:
  python push_report_to_notion.py report.json           # 推送单个报告
  python push_report_to_notion.py reports/NVDA.json     # 指定路径
  python push_report_to_notion.py reports/              # 推送目录下所有 .json

期望的 JSON 格式（Codex 写出此格式，本脚本读取推送）:
{
  "ticker":           "NVDA",             # 必填，股票代码
  "name":             "NVIDIA",           # 公司名
  "date":             "2026-05-08",       # 分析日期
  "market":           "US",              # US / A / HK

  "decision":         "buy",             # buy / watch / hold / avoid
  "confidence":       "high",            # high / medium / low
  "time_horizon":     "6-12 months",     # 建议持有周期

  "price":            875.0,             # 当前价（分析时）
  "currency":         "USD",             # USD / CNY / HKD

  "forward_pe":       28.5,              # 预期市盈率
  "peg":              0.82,              # PEG
  "revenue_growth":   120.0,             # 营收增速 %
  "gross_margin":     71.0,              # 毛利率 %
  "market_cap":       "2.1T",            # 市值（字符串，自由格式）

  "summary":          "...",             # 核心结论一段话
  "bull_case":        "...",             # 看多逻辑
  "bear_case":        "...",             # 看空逻辑
  "risks":            "...",             # 风险与触发因素
  "next_actions":     "...",             # 后续跟踪事项

  "agents": {                            # 可选：各角色详细分析
    "market_analyst":      "...",
    "fundamental_analyst": "...",
    "news_analyst":        "...",
    "sentiment_analyst":   "...",
    "bull_researcher":     "...",
    "bear_researcher":     "...",
    "risk_manager":        "...",
    "decision_maker":      "..."
  }
}
"""

import sys, io, json, os, glob, argparse
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests
sys.path.insert(0, 'D:/project')
from stocks_config import NOTION_TOKEN

PAGE_ID = "35a608063a3b805c82c8e212fd1eb6a3"  # 股票投研数据
HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Content-Type": "application/json",
    "Notion-Version": "2022-06-28",
}

# ── Notion 块构造 ──
def rich(t, bold=False, color="default"):
    node = {"type": "text", "text": {"content": str(t)}}
    ann = {}
    if bold: ann["bold"] = True
    if color != "default": ann["color"] = color
    if ann: node["annotations"] = ann
    return node

def h2(t): return {"object":"block","type":"heading_2","heading_2":{"rich_text":[rich(t)]}}
def h3(t): return {"object":"block","type":"heading_3","heading_3":{"rich_text":[rich(t)]}}

def para(t):
    return {"object":"block","type":"paragraph","paragraph":{"rich_text":[rich(t)]}}

def blt(t):
    return {"object":"block","type":"bulleted_list_item","bulleted_list_item":{"rich_text":[rich(t)]}}

def div():
    return {"object":"block","type":"divider","divider":{}}

def callout(t, emoji="💡", color="default"):
    return {
        "object":"block","type":"callout",
        "callout":{
            "rich_text":[rich(t)],
            "icon":{"type":"emoji","emoji":emoji},
            "color": color,
        }
    }

def cell(t, bold=False):
    return [{"type":"text","text":{"content":str(t)}, **({"annotations":{"bold":True}} if bold else {})}]

def tr(cells):
    return {"object":"block","type":"table_row","table_row":{"cells":cells}}

def table(headers, rows_data):
    header_row = tr([cell(h, bold=True) for h in headers])
    data_rows  = [tr([cell(v) for v in row]) for row in rows_data]
    return {
        "object":"block","type":"table",
        "table":{
            "table_width": len(headers),
            "has_column_header": True,
            "has_row_header": False,
            "children": [header_row] + data_rows,
        }
    }

def toggle(title_text, children):
    """可折叠块，用于存放各角色详细分析"""
    return {
        "object": "block",
        "type": "toggle",
        "toggle": {
            "rich_text": [rich(title_text, bold=True)],
            "children": children
        }
    }

def append_blocks(blocks, page_id=None):
    pid = page_id or PAGE_ID
    url = f"https://api.notion.com/v1/blocks/{pid}/children"
    for i in range(0, len(blocks), 100):
        body = json.dumps({"children": blocks[i:i+100]}, ensure_ascii=False)
        r = requests.patch(url, headers=HEADERS, data=body.encode('utf-8'), timeout=30)
        if not r.ok:
            raise RuntimeError(f"Notion 推送失败 {r.status_code}: {r.text[:400]}")

# ── 报告 → Notion 块 ──
DECISION_STYLE = {
    "buy":   ("📈", "green_background",  "买入"),
    "watch": ("👀", "yellow_background", "观察"),
    "hold":  ("⏸️",  "blue_background",   "持有"),
    "avoid": ("🚫", "red_background",    "回避"),
}

CONFIDENCE_ZH = {"high": "高", "medium": "中", "low": "低"}

def fmt(v, suffix=""):
    if v is None: return "N/A"
    return f"{v}{suffix}"

def build_report_blocks(r):
    blocks = []

    decision = (r.get("decision") or "watch").lower()
    emoji, bg_color, decision_zh = DECISION_STYLE.get(decision, ("💡", "gray_background", decision))
    confidence = CONFIDENCE_ZH.get(r.get("confidence", ""), r.get("confidence", ""))
    ticker   = r.get("ticker", "?")
    name     = r.get("name", "")
    date     = r.get("date", "")
    market   = r.get("market", "")
    currency = r.get("currency", "")

    # 标题行
    blocks.append(div())
    title = f"{ticker}  {name}  |  {market}  |  {date}"
    blocks.append(h2(title))

    # 决策 Callout
    decision_line = (
        f"决策：{decision_zh}  |  置信度：{confidence}  |  周期：{r.get('time_horizon','—')}"
    )
    blocks.append(callout(decision_line, emoji=emoji, color=bg_color))

    # 估值快照表
    price_str = f"{currency} {r['price']:.2f}" if r.get("price") else "N/A"
    peg_val   = r.get("peg")
    peg_str   = f"{peg_val:.2f}" if peg_val is not None else "N/A"
    blocks.append(table(
        ["当前价", "Forward PE", "PEG", "营收增速", "毛利率", "市值"],
        [[
            price_str,
            fmt(r.get("forward_pe"), "x"),
            peg_str,
            fmt(r.get("revenue_growth"), "%") if r.get("revenue_growth") else "N/A",
            fmt(r.get("gross_margin"),   "%") if r.get("gross_margin")   else "N/A",
            r.get("market_cap") or "N/A",
        ]]
    ))

    # 核心结论
    if r.get("summary"):
        blocks.append(h3("核心结论"))
        blocks.append(para(r["summary"]))

    # 产品与技术
    if r.get("products"):
        blocks.append(h3("产品"))
        blocks.append(para(r["products"]))
    if r.get("technology"):
        blocks.append(h3("技术"))
        blocks.append(para(r["technology"]))
    if r.get("applications"):
        blocks.append(h3("应用场景"))
        blocks.append(para(r["applications"]))

    # 业务与客户
    if r.get("business_volume"):
        blocks.append(h3("业务规模"))
        blocks.append(para(r["business_volume"]))
    if r.get("customers"):
        blocks.append(h3("客户"))
        blocks.append(para(r["customers"]))

    # 竞争与IPO
    if r.get("competition"):
        blocks.append(h3("竞争格局"))
        blocks.append(para(r["competition"]))
    if r.get("ipo_timeline"):
        blocks.append(h3("IPO时间线"))
        blocks.append(callout(r["ipo_timeline"], emoji="⏳", color="gray_background"))

    # 看多 / 看空
    if r.get("bull_case") or r.get("bear_case"):
        blocks.append(h3("多空辩论"))
        if r.get("bull_case"):
            blocks.append(callout(f"📈 看多：{r['bull_case']}", emoji="📈", color="green_background"))
        if r.get("bear_case"):
            blocks.append(callout(f"📉 看空：{r['bear_case']}", emoji="📉", color="red_background"))

    # 风险
    if r.get("risks"):
        blocks.append(h3("风险与触发因素"))
        blocks.append(para(r["risks"]))

    # 后续跟踪
    if r.get("next_actions"):
        blocks.append(h3("后续跟踪"))
        blocks.append(para(r["next_actions"]))

    # 各角色详细分析（折叠）
    agents = r.get("agents") or {}
    if agents:
        agent_zh = {
            "market_analyst":      "📊 市场/技术分析师",
            "fundamental_analyst": "📋 基本面分析师",
            "news_analyst":        "📰 新闻分析师",
            "sentiment_analyst":   "💬 情绪分析师",
            "bull_researcher":     "📈 看多研究员",
            "bear_researcher":     "📉 看空研究员",
            "risk_manager":        "⚠️ 风险管理",
            "decision_maker":      "🎯 决策制定者",
        }
        agent_children = []
        for key, label in agent_zh.items():
            if agents.get(key):
                agent_children.append(h3(label))
                # 长文本按段落拆分
                for line in agents[key].split("\n"):
                    line = line.strip()
                    if line:
                        agent_children.append(para(line))
        if agent_children:
            blocks.append(toggle("展开：8角色完整分析", agent_children))

    return blocks

# ── 主程序 ──
def push_file(json_path):
    with open(json_path, encoding='utf-8-sig') as f:
        report = json.load(f)
    ticker = report.get("ticker", os.path.basename(json_path))
    print(f"  推送报告：{ticker} ({json_path})")
    blks = build_report_blocks(report)
    append_blocks(blks)
    print(f"  [OK] {ticker} 已写入 Notion")

def main():
    global PAGE_ID
    parser = argparse.ArgumentParser(description="Codex 股票分析报告 → Notion")
    parser.add_argument("path", nargs="+", help="JSON 报告文件路径或目录")
    parser.add_argument("--page", default=PAGE_ID, help="目标 Notion 页面 ID（可选）")
    args = parser.parse_args()

    if args.page != PAGE_ID:
        PAGE_ID = args.page.replace("-","").split("/")[-1]

    files = []
    for p in args.path:
        if os.path.isdir(p):
            files += sorted(glob.glob(os.path.join(p, "*.json")))
        elif os.path.isfile(p):
            files.append(p)
        else:
            print(f"[WARN] 找不到：{p}")

    if not files:
        print("没有找到任何 JSON 文件")
        sys.exit(1)

    print(f"找到 {len(files)} 个报告文件，推送到 Notion...")
    for f in files:
        push_file(f)

    print(f"\n完成。页面：https://www.notion.so/{PAGE_ID.replace('-','')}")

if __name__ == "__main__":
    main()
