#!/usr/bin/env python3
"""
将产业宏观扫描结果推送到 Notion 页面
目标页面: https://www.notion.so/359608063a3b809e96dfffbeaf2c74d4
"""
import sys, os, io, json, requests
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

sys.path.insert(0, 'D:/project')
from stocks_config import NOTION_TOKEN

PAGE_ID = "359608063a3b809e96dfffbeaf2c74d4"
HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Content-Type": "application/json",
    "Notion-Version": "2022-06-28",
}

# ── 扫描结果（2026-05-08 运行）──
RESULTS = [
    {"industry":"国防军工","score":3,"rev_avg_yoy":2.5,"np_avg_yoy":28.9,"latest_gm":24.8,"gm_change":-9.6,"cl_trend":"up","cx_trend":"up","red_flags":["毛利率累计下降超8pct"],"latest_rev":2389,"scores":{"营收增速":0,"利润增速":1,"毛利率":0,"合同负债":1,"资本开支":1}},
    {"industry":"通用设备","score":3,"rev_avg_yoy":1.5,"np_avg_yoy":0.8,"latest_gm":25.8,"gm_change":3.1,"cl_trend":"up","cx_trend":"up","red_flags":[],"latest_rev":1753,"scores":{"营收增速":0,"利润增速":0,"毛利率":1,"合同负债":1,"资本开支":1}},
    {"industry":"电池","score":2,"rev_avg_yoy":17.0,"np_avg_yoy":-6.1,"latest_gm":14.4,"gm_change":-5.8,"cl_trend":"up","cx_trend":"down","red_flags":[],"latest_rev":None,"scores":{"营收增速":1,"利润增速":0,"毛利率":0,"合同负债":1,"资本开支":0}},
    {"industry":"计算机设备","score":2,"rev_avg_yoy":-2.8,"np_avg_yoy":12.8,"latest_gm":35.4,"gm_change":1.8,"cl_trend":"down","cx_trend":"down","red_flags":["订单+资本开支双收缩"],"latest_rev":None,"scores":{"营收增速":0,"利润增速":1,"毛利率":1,"合同负债":0,"资本开支":0}},
    {"industry":"小金属","score":1,"rev_avg_yoy":8.0,"np_avg_yoy":9.7,"latest_gm":21.4,"gm_change":-1.4,"cl_trend":"down","cx_trend":"up","red_flags":[],"latest_rev":None,"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":1}},
    {"industry":"半导体","score":1,"rev_avg_yoy":6.0,"np_avg_yoy":-56.3,"latest_gm":28.6,"gm_change":-7.4,"cl_trend":"up","cx_trend":"down","red_flags":["利润持续大幅恶化"],"latest_rev":None,"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":1,"资本开支":0}},
    {"industry":"自动化设备","score":1,"rev_avg_yoy":4.4,"np_avg_yoy":-19.1,"latest_gm":27.7,"gm_change":-8.6,"cl_trend":"down","cx_trend":"up","red_flags":["毛利率累计下降超8pct"],"latest_rev":None,"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":1}},
    {"industry":"电力设备","score":0,"rev_avg_yoy":42.9,"np_avg_yoy":-106.3,"latest_gm":12.8,"gm_change":-4.5,"cl_trend":"down","cx_trend":"down","red_flags":["利润持续大幅恶化","订单+资本开支双收缩"],"latest_rev":None,"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":0}},
    {"industry":"机械设备","score":0,"rev_avg_yoy":10.7,"np_avg_yoy":-37.6,"latest_gm":19.6,"gm_change":-1.6,"cl_trend":"down","cx_trend":"down","red_flags":["利润持续大幅恶化","订单+资本开支双收缩"],"latest_rev":None,"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":0}},
    {"industry":"稀土","score":0,"rev_avg_yoy":2.7,"np_avg_yoy":28.0,"latest_gm":11.4,"gm_change":-4.8,"cl_trend":"down","cx_trend":"down","red_flags":["订单+资本开支双收缩"],"latest_rev":None,"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":0}},
    {"industry":"玻璃玻纤","score":0,"rev_avg_yoy":-0.5,"np_avg_yoy":-102.3,"latest_gm":12.1,"gm_change":-6.3,"cl_trend":"down","cx_trend":"down","red_flags":["利润持续大幅恶化","订单+资本开支双收缩"],"latest_rev":None,"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":0}},
]

STARS = {5:'★★★★★', 4:'★★★★', 3:'★★★', 2:'★★', 1:'★', 0:'—'}

def verdict(s):
    if s >= 4: return '强景气'
    if s == 3: return '温和景气'
    if s == 2: return '景气一般'
    return '景气偏弱'

def fmt_pct(v):
    if v is None: return 'N/A'
    arrow = '▲' if v > 0 else '▼'
    return f"{arrow}{abs(v):.1f}%"

def cell(text, bold=False):
    t = {"type": "text", "text": {"content": str(text)}}
    if bold:
        t["annotations"] = {"bold": True}
    return [t]

def table_row(cells):
    return {
        "object": "block",
        "type": "table_row",
        "table_row": {"cells": cells}
    }

def rich_text(content, bold=False, color="default"):
    t = {"type": "text", "text": {"content": content}}
    if bold or color != "default":
        t["annotations"] = {"bold": bold, "color": color}
    return t

def heading2(text):
    return {
        "object": "block", "type": "heading_2",
        "heading_2": {"rich_text": [rich_text(text)]}
    }

def heading3(text):
    return {
        "object": "block", "type": "heading_3",
        "heading_3": {"rich_text": [rich_text(text)]}
    }

def paragraph(text, bold=False):
    return {
        "object": "block", "type": "paragraph",
        "paragraph": {"rich_text": [rich_text(text, bold=bold)]}
    }

def bullet(text):
    return {
        "object": "block", "type": "bulleted_list_item",
        "bulleted_list_item": {"rich_text": [rich_text(text)]}
    }

def divider():
    return {"object": "block", "type": "divider", "divider": {}}

def build_ranking_table(results):
    header = table_row([
        cell("排名", bold=True), cell("行业", bold=True), cell("评分", bold=True),
        cell("营收均增", bold=True), cell("利润均增", bold=True),
        cell("最新毛利率", bold=True), cell("毛利率变化", bold=True),
        cell("景气判断", bold=True), cell("红旗", bold=True),
    ])
    rows = [header]
    for i, r in enumerate(results, 1):
        stars = STARS.get(r['score'], '—')
        gm = f"{r['latest_gm']:.1f}%" if r['latest_gm'] else 'N/A'
        gmc = f"{r['gm_change']:+.1f}pct" if r['gm_change'] else 'N/A'
        flags = ' / '.join(r['red_flags']) if r['red_flags'] else ''
        rows.append(table_row([
            cell(str(i)),
            cell(r['industry']),
            cell(f"{r['score']}/5 {stars}"),
            cell(fmt_pct(r['rev_avg_yoy'])),
            cell(fmt_pct(r['np_avg_yoy'])),
            cell(gm),
            cell(gmc),
            cell(verdict(r['score'])),
            cell(flags),
        ]))
    return {
        "object": "block", "type": "table",
        "table": {
            "table_width": 9,
            "has_column_header": True,
            "has_row_header": False,
            "children": rows,
        }
    }

def build_indicator_table(results):
    header = table_row([
        cell("行业", bold=True), cell("营收", bold=True), cell("利润", bold=True),
        cell("毛利率", bold=True), cell("合同负债", bold=True), cell("资本开支", bold=True),
    ])
    rows = [header]
    for r in results:
        sc = r['scores']
        rows.append(table_row([
            cell(r['industry']),
            cell("[+]" if sc['营收增速'] else "[ ]"),
            cell("[+]" if sc['利润增速'] else "[ ]"),
            cell("[+]" if sc['毛利率'] else "[ ]"),
            cell("[+]" if sc['合同负债'] else "[ ]"),
            cell("[+]" if sc['资本开支'] else "[ ]"),
        ]))
    return {
        "object": "block", "type": "table",
        "table": {
            "table_width": 6,
            "has_column_header": True,
            "has_row_header": False,
            "children": rows,
        }
    }

def append_blocks(page_id, blocks):
    url = f"https://api.notion.com/v1/blocks/{page_id}/children"
    # Split into batches of 100 (Notion limit)
    for i in range(0, len(blocks), 100):
        batch = blocks[i:i+100]
        body = json.dumps({"children": batch}, ensure_ascii=False)
        resp = requests.patch(url, headers=HEADERS, data=body.encode('utf-8'))
        if not resp.ok:
            print(f"[ERROR] {resp.status_code}: {resp.text[:500]}")
            return False
    return True

def main():
    growth = [r for r in RESULTS if r['score'] >= 3]
    danger = [r for r in RESULTS if r['score'] <= 1 and r['red_flags']]

    blocks = [
        heading2("产业宏观扫描报告  2026-05-08"),
        paragraph(f"扫描行业：{len(RESULTS)} 个  |  策略：5大指标，满分5分  |  数据来源：akshare（同花顺/新浪财务）"),
        divider(),

        heading3("一、景气度排名"),
        build_ranking_table(RESULTS),

        divider(),
        heading3("二、五大指标明细"),
        build_indicator_table(RESULTS),

        divider(),
        heading3("三、增长型黑洞（评分 >= 3）"),
    ]

    if growth:
        for r in growth:
            rev = f"{r['latest_rev']:.0f}亿" if r['latest_rev'] else 'N/A'
            blocks.append(bullet(
                f"{r['industry']}  {r['score']}/5分  "
                f"营收均增{fmt_pct(r['rev_avg_yoy'])}  "
                f"利润均增{fmt_pct(r['np_avg_yoy'])}  "
                f"毛利率{r['latest_gm']:.1f}%  "
                f"行业规模≈{rev}"
                + (f"  [!] {' / '.join(r['red_flags'])}" if r['red_flags'] else "")
            ))
    else:
        blocks.append(bullet("本次扫描未发现强景气行业"))

    blocks.append(heading3("四、死亡型黑洞（评分 <= 1 且有红旗）"))
    if danger:
        for r in danger:
            blocks.append(bullet(
                f"{r['industry']}  {r['score']}/5分  红旗：{' / '.join(r['red_flags'])}"
            ))
    else:
        blocks.append(bullet("无"))

    blocks.append(divider())
    blocks.append(paragraph("注：营收增速达标标准 >= 15% 且趋势向上；利润增速达标标准 > 0% 且持续上升；毛利率达标须上升 >= 1pct；合同负债和资本开支须趋势向上。"))

    print(f"推送 {len(blocks)} 个块到 Notion...")
    ok = append_blocks(PAGE_ID, blocks)
    if ok:
        print("[OK] 推送成功")
        print(f"页面地址：https://www.notion.so/{PAGE_ID.replace('-', '')}")
    else:
        print("[FAIL] 推送失败，请检查 Token 和页面权限")

if __name__ == '__main__':
    main()
