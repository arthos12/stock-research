#!/usr/bin/env python3
"""推送第二批扫描结果（芯片/CPO/机器人）到 Notion"""
import sys, io, json, requests
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

sys.path.insert(0, 'D:/project')
from stocks_config import NOTION_TOKEN

PAGE_ID = "359608063a3b809e96dfffbeaf2c74d4"
HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Content-Type": "application/json",
    "Notion-Version": "2022-06-28",
}

RESULTS = [
    {"industry":"光学光电子","score":3,"rev_avg_yoy":-0.1,"np_avg_yoy":-34.8,"latest_gm":17.0,"gm_change":5.3,"cl_trend":"up","cx_trend":"up","red_flags":["利润持续大幅恶化"],"latest_rev":6790,"scores":{"营收增速":0,"利润增速":0,"毛利率":1,"合同负债":1,"资本开支":1}},
    {"industry":"集成电路制造","score":2,"rev_avg_yoy":21.1,"np_avg_yoy":52.6,"latest_gm":22.5,"gm_change":-4.3,"cl_trend":"down","cx_trend":"up","red_flags":[],"latest_rev":None,"scores":{"营收增速":0,"利润增速":1,"毛利率":0,"合同负债":0,"资本开支":1}},
    {"industry":"数字芯片设计","score":2,"rev_avg_yoy":11.6,"np_avg_yoy":22.6,"latest_gm":35.9,"gm_change":0.2,"cl_trend":"down","cx_trend":"up","red_flags":[],"latest_rev":None,"scores":{"营收增速":0,"利润增速":1,"毛利率":0,"合同负债":0,"资本开支":1}},
    {"industry":"机器人","score":2,"rev_avg_yoy":1.5,"np_avg_yoy":-129.9,"latest_gm":21.7,"gm_change":-5.9,"cl_trend":"up","cx_trend":"up","red_flags":["利润持续大幅恶化"],"latest_rev":None,"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":1,"资本开支":1}},
    {"industry":"集成电路封测","score":1,"rev_avg_yoy":5.9,"np_avg_yoy":-33.7,"latest_gm":19.6,"gm_change":-8.7,"cl_trend":"down","cx_trend":"up","red_flags":["毛利率累计下降超8pct","利润持续大幅恶化"],"latest_rev":None,"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":1}},
    {"industry":"模拟芯片设计","score":1,"rev_avg_yoy":3.8,"np_avg_yoy":-40.4,"latest_gm":35.0,"gm_change":-7.8,"cl_trend":"up","cx_trend":"down","red_flags":["利润持续大幅恶化"],"latest_rev":None,"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":1,"资本开支":0}},
    {"industry":"通信网络设备及器件","score":0,"rev_avg_yoy":0.0,"np_avg_yoy":-37.2,"latest_gm":28.3,"gm_change":-4.6,"cl_trend":"down","cx_trend":"down","red_flags":["利润持续大幅恶化","订单+资本开支双收缩"],"latest_rev":None,"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":0}},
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

def cell(text): return [{"type":"text","text":{"content":str(text)}}]
def cell_bold(text): return [{"type":"text","text":{"content":str(text)},"annotations":{"bold":True}}]

def table_row(cells):
    return {"object":"block","type":"table_row","table_row":{"cells":cells}}

def rich(text, bold=False):
    t = {"type":"text","text":{"content":text}}
    if bold: t["annotations"] = {"bold":True}
    return t

def h2(text): return {"object":"block","type":"heading_2","heading_2":{"rich_text":[rich(text)]}}
def h3(text): return {"object":"block","type":"heading_3","heading_3":{"rich_text":[rich(text)]}}
def para(text): return {"object":"block","type":"paragraph","paragraph":{"rich_text":[rich(text)]}}
def blt(text): return {"object":"block","type":"bulleted_list_item","bulleted_list_item":{"rich_text":[rich(text)]}}
def div(): return {"object":"block","type":"divider","divider":{}}

def ranking_table(results):
    rows = [table_row([cell_bold("排名"),cell_bold("行业"),cell_bold("评分"),cell_bold("营收均增"),cell_bold("利润均增"),cell_bold("最新毛利率"),cell_bold("毛利率变化"),cell_bold("景气判断"),cell_bold("红旗")])]
    for i,r in enumerate(results,1):
        gm = f"{r['latest_gm']:.1f}%" if r['latest_gm'] else 'N/A'
        gmc = f"{r['gm_change']:+.1f}pct" if r['gm_change'] else 'N/A'
        flags = ' / '.join(r['red_flags']) if r['red_flags'] else ''
        rows.append(table_row([cell(i),cell(r['industry']),cell(f"{r['score']}/5 {STARS.get(r['score'],'—')}"),cell(fmt_pct(r['rev_avg_yoy'])),cell(fmt_pct(r['np_avg_yoy'])),cell(gm),cell(gmc),cell(verdict(r['score'])),cell(flags)]))
    return {"object":"block","type":"table","table":{"table_width":9,"has_column_header":True,"has_row_header":False,"children":rows}}

def indicator_table(results):
    rows = [table_row([cell_bold("行业"),cell_bold("营收"),cell_bold("利润"),cell_bold("毛利率"),cell_bold("合同负债"),cell_bold("资本开支")])]
    for r in results:
        sc = r['scores']
        rows.append(table_row([cell(r['industry']),cell("[+]" if sc['营收增速'] else "[ ]"),cell("[+]" if sc['利润增速'] else "[ ]"),cell("[+]" if sc['毛利率'] else "[ ]"),cell("[+]" if sc['合同负债'] else "[ ]"),cell("[+]" if sc['资本开支'] else "[ ]")]))
    return {"object":"block","type":"table","table":{"table_width":6,"has_column_header":True,"has_row_header":False,"children":rows}}

def append_blocks(page_id, blocks):
    url = f"https://api.notion.com/v1/blocks/{page_id}/children"
    for i in range(0, len(blocks), 100):
        body = json.dumps({"children": blocks[i:i+100]}, ensure_ascii=False)
        resp = requests.patch(url, headers=HEADERS, data=body.encode('utf-8'))
        if not resp.ok:
            print(f"[ERROR] {resp.status_code}: {resp.text[:300]}")
            return False
    return True

growth = [r for r in RESULTS if r['score'] >= 3]
danger = [r for r in RESULTS if r['score'] <= 1 and r['red_flags']]

blocks = [
    div(),
    h2("芯片 / CPO / 机器人  补充扫描  2026-05-08"),
    para("新增板块：模拟芯片设计、数字芯片设计、集成电路制造、集成电路封测、光学光电子（CPO/光模块）、通信网络设备及器件、机器人"),
    h3("一、景气度排名"),
    ranking_table(RESULTS),
    div(),
    h3("二、五大指标明细"),
    indicator_table(RESULTS),
    div(),
    h3("三、关键发现"),
]

if growth:
    for r in growth:
        rev = f"{r['latest_rev']:.0f}亿" if r['latest_rev'] else 'N/A'
        note = f"  [!] {' / '.join(r['red_flags'])}" if r['red_flags'] else ""
        blocks.append(blt(f"【增长型黑洞】{r['industry']}  {r['score']}/5分  毛利率{r['latest_gm']:.1f}% (+{r['gm_change']:.1f}pct)  行业规模≈{rev}{note}"))

blocks.append(blt("光学光电子（CPO/光模块）：毛利率+5.3pct、合同负债+资本开支双增，但利润下滑——头部公司（中际旭创等）可能被低市净率筛选漏掉，需单独深挖"))
blocks.append(blt("集成电路制造：营收+21%、利润+52%，但合同负债下降，需关注后续订单是否持续"))
blocks.append(blt("机器人：订单+资本开支积极，但行业整体仍亏损扩大，属于早期投入阶段"))

if danger:
    for r in danger:
        blocks.append(blt(f"【死亡型黑洞】{r['industry']}  {r['score']}/5分  红旗：{' / '.join(r['red_flags'])}"))

print(f"推送 {len(blocks)} 个块...")
ok = append_blocks(PAGE_ID, blocks)
print("[OK] 成功" if ok else "[FAIL] 失败")
