#!/usr/bin/env python3
"""
把 industry_stocks_full.json 推送到 Notion
用法：.venv\Scripts\python.exe push_industry_to_notion.py
"""
import sys, io, json, requests
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, 'D:/project')
from stocks_config import NOTION_TOKEN

PAGE_ID = "35a608063a3b805c82c8e212fd1eb6a3"
HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Content-Type": "application/json",
    "Notion-Version": "2022-06-28",
}

def rich(t, bold=False):
    node = {"type": "text", "text": {"content": str(t)}}
    if bold: node["annotations"] = {"bold": True}
    return node

def h2(t):
    return {"object":"block","type":"heading_2","heading_2":{"rich_text":[rich(t)]}}
def h3(t):
    return {"object":"block","type":"heading_3","heading_3":{"rich_text":[rich(t)]}}
def para(t):
    return {"object":"block","type":"paragraph","paragraph":{"rich_text":[rich(t)]}}
def div():
    return {"object":"block","type":"divider","divider":{}}
def callout(t, emoji="💡"):
    return {"object":"block","type":"callout","callout":{"rich_text":[rich(t)],"icon":{"type":"emoji","emoji":emoji}}}
def cell(t, bold=False):
    return [{"type":"text","text":{"content":str(t)},**({"annotations":{"bold":True}} if bold else {})}]
def tr(cells):
    return {"object":"block","type":"table_row","table_row":{"cells":cells}}
def table(headers, rows):
    return {
        "object":"block","type":"table",
        "table":{
            "table_width": len(headers),
            "has_column_header": True,
            "has_row_header": False,
            "children": [tr([cell(h, bold=True) for h in headers])] +
                        [tr([cell(v) for v in r]) for r in rows]
        }
    }

def api_get(url, params=None):
    r = requests.get(url, headers=HEADERS, params=params, timeout=30)
    r.raise_for_status()
    return r.json()

def api_delete(block_id):
    requests.delete(f"https://api.notion.com/v1/blocks/{block_id}", headers=HEADERS, timeout=30)

def clear_page():
    blocks, cursor = [], None
    while True:
        params = {"page_size": 100}
        if cursor: params["start_cursor"] = cursor
        data = api_get(f"https://api.notion.com/v1/blocks/{PAGE_ID}/children", params)
        blocks += data.get("results", [])
        if not data.get("has_more"): break
        cursor = data.get("next_cursor")
    print(f"删除 {len(blocks)} 个旧块...")
    for b in blocks:
        api_delete(b["id"])
    print("清空完成")

def append_blocks(blocks):
    url = f"https://api.notion.com/v1/blocks/{PAGE_ID}/children"
    for i in range(0, len(blocks), 100):
        body = json.dumps({"children": blocks[i:i+100]}, ensure_ascii=False)
        r = requests.patch(url, headers=HEADERS, data=body.encode("utf-8"), timeout=30)
        if not r.ok:
            print(f"[ERROR] {r.status_code}: {r.text[:200]}")
            return False
    return True

def fmt(val, digits=1):
    try:
        v = float(val)
        if v <= 0 or v != v: return "-"
        return f"{v:.{digits}f}"
    except:
        return "-"

def build_blocks(data):
    blocks = [
        h2("AI基建 + 新能源 — 核心产业成分股"),
        para("更新：2026-05-09  |  数据来源：东方财富行业板（官方分类）  |  按市净率从低到高排"),
        callout("共10个产业。AI基建6个赛道（含光模块/CPO手动精选16家）+ 新能源4个赛道。PB低 = 估值洼地候选，结合PE和成长性综合判断。", "📊"),
        div(),
    ]

    theme_icons = {"AI基建": "🤖", "新能源": "⚡"}
    current_theme = None

    for name, info in data.items():
        theme = info.get("theme", "")
        if theme != current_theme:
            current_theme = theme
            icon = theme_icons.get(theme, "🔹")
            blocks.append(h2(f"{icon} {theme}"))

        bk = info.get("bk", "")
        note = info.get("note", "")
        count = info.get("count", 0)
        stocks = info.get("stocks", [])

        blocks.append(h3(f"{name}  ({bk})  — {count} 家"))
        blocks.append(callout(note, "📌"))

        # 光模块/CPO 有业务描述列，其他板块没有
        has_desc = any(s.get("业务") for s in stocks[:1])
        if has_desc:
            headers = ["代码", "名称", "最新价", "PB", "PE(动态)", "业务定位"]
        else:
            headers = ["代码", "名称", "最新价", "PB", "PE(动态)", "涨跌幅%"]
        rows = []
        for s in stocks[:99]:
            last_col = s.get("业务", "") if has_desc else fmt(s.get("涨跌幅"), 2)
            rows.append([
                s.get("代码", ""),
                s.get("名称", ""),
                fmt(s.get("最新价"), 2),
                fmt(s.get("市净率"), 1),
                fmt(s.get("市盈率(动态)"), 0),
                last_col,
            ])
        blocks.append(table(headers, rows))
        blocks.append(div())

    return blocks


if __name__ == "__main__":
    with open("D:/project/data/industry_stocks_full.json", encoding="utf-8") as f:
        data = json.load(f)

    total = sum(v["count"] for v in data.values())
    print(f"加载 {len(data)} 个产业，共 {total} 家公司")
    print("清空页面...")
    clear_page()

    print("构建块...")
    blocks = build_blocks(data)
    print(f"推送 {len(blocks)} 个块...")
    ok = append_blocks(blocks)
    if ok:
        print("推送完成 ✅")
    else:
        print("推送失败 ❌")
