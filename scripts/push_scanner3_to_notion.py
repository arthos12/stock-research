#!/usr/bin/env python3
"""推送第三批扫描 + 全局综合报告到 Notion"""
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

# ── 全部扫描结果（三批合并）──
ALL_RESULTS = [
    # AI 基建 / 算力产业链
    {"group":"AI基建","industry":"光学光电子","score":3,"rev_avg_yoy":-0.1,"np_avg_yoy":-34.8,"latest_gm":17.0,"gm_change":5.3,"cl_trend":"up","cx_trend":"up","red_flags":["利润持续大幅恶化"],"scores":{"营收增速":0,"利润增速":0,"毛利率":1,"合同负债":1,"资本开支":1}},
    {"group":"AI基建","industry":"集成电路制造","score":2,"rev_avg_yoy":21.1,"np_avg_yoy":52.6,"latest_gm":22.5,"gm_change":-4.3,"cl_trend":"down","cx_trend":"up","red_flags":[],"scores":{"营收增速":0,"利润增速":1,"毛利率":0,"合同负债":0,"资本开支":1}},
    {"group":"AI基建","industry":"数字芯片设计","score":2,"rev_avg_yoy":11.6,"np_avg_yoy":22.6,"latest_gm":35.9,"gm_change":0.2,"cl_trend":"down","cx_trend":"up","red_flags":[],"scores":{"营收增速":0,"利润增速":1,"毛利率":0,"合同负债":0,"资本开支":1}},
    {"group":"AI基建","industry":"半导体设备","score":2,"rev_avg_yoy":20.0,"np_avg_yoy":0.5,"latest_gm":32.9,"gm_change":-6.6,"cl_trend":"up","cx_trend":"up","red_flags":[],"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":1,"资本开支":1}},
    {"group":"AI基建","industry":"被动元件","score":2,"rev_avg_yoy":10.0,"np_avg_yoy":7.1,"latest_gm":27.9,"gm_change":-2.5,"cl_trend":"up","cx_trend":"up","red_flags":[],"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":1,"资本开支":1}},
    {"group":"AI基建","industry":"印制电路板","score":2,"rev_avg_yoy":5.7,"np_avg_yoy":-23.7,"latest_gm":18.8,"gm_change":-1.6,"cl_trend":"up","cx_trend":"up","red_flags":[],"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":1,"资本开支":1}},
    {"group":"AI基建","industry":"计算机设备","score":2,"rev_avg_yoy":-2.8,"np_avg_yoy":12.8,"latest_gm":35.4,"gm_change":1.8,"cl_trend":"down","cx_trend":"down","red_flags":["订单+资本开支双收缩"],"scores":{"营收增速":0,"利润增速":1,"毛利率":1,"合同负债":0,"资本开支":0}},
    {"group":"AI基建","industry":"模拟芯片设计","score":1,"rev_avg_yoy":3.8,"np_avg_yoy":-40.4,"latest_gm":35.0,"gm_change":-7.8,"cl_trend":"up","cx_trend":"down","red_flags":["利润持续大幅恶化"],"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":1,"资本开支":0}},
    {"group":"AI基建","industry":"半导体","score":1,"rev_avg_yoy":6.0,"np_avg_yoy":-56.3,"latest_gm":28.6,"gm_change":-7.4,"cl_trend":"up","cx_trend":"down","red_flags":["利润持续大幅恶化"],"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":1,"资本开支":0}},
    {"group":"AI基建","industry":"集成电路封测","score":1,"rev_avg_yoy":5.9,"np_avg_yoy":-33.7,"latest_gm":19.6,"gm_change":-8.7,"cl_trend":"down","cx_trend":"up","red_flags":["毛利率累计下降超8pct","利润持续大幅恶化"],"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":1}},
    {"group":"AI基建","industry":"半导体材料","score":1,"rev_avg_yoy":20.9,"np_avg_yoy":-27.8,"latest_gm":24.5,"gm_change":-12.8,"cl_trend":"down","cx_trend":"up","red_flags":["毛利率累计下降超8pct"],"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":1}},
    {"group":"AI基建","industry":"通信网络设备及器件","score":0,"rev_avg_yoy":0.0,"np_avg_yoy":-37.2,"latest_gm":28.3,"gm_change":-4.6,"cl_trend":"down","cx_trend":"down","red_flags":["利润持续大幅恶化","订单+资本开支双收缩"],"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":0}},
    # 资源 / 材料 / 机器人
    {"group":"资源材料","industry":"贵金属","score":5,"rev_avg_yoy":29.1,"np_avg_yoy":32.6,"latest_gm":26.1,"gm_change":5.5,"cl_trend":"up","cx_trend":"up","red_flags":[],"scores":{"营收增速":1,"利润增速":1,"毛利率":1,"合同负债":1,"资本开支":1}},
    {"group":"资源材料","industry":"机器人","score":2,"rev_avg_yoy":1.5,"np_avg_yoy":-129.9,"latest_gm":21.7,"gm_change":-5.9,"cl_trend":"up","cx_trend":"up","red_flags":["利润持续大幅恶化"],"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":1,"资本开支":1}},
    {"group":"资源材料","industry":"磁性材料","score":2,"rev_avg_yoy":9.7,"np_avg_yoy":35.1,"latest_gm":20.6,"gm_change":-1.8,"cl_trend":"up","cx_trend":"down","red_flags":[],"scores":{"营收增速":0,"利润增速":1,"毛利率":0,"合同负债":1,"资本开支":0}},
    {"group":"资源材料","industry":"小金属","score":1,"rev_avg_yoy":8.0,"np_avg_yoy":9.7,"latest_gm":21.4,"gm_change":-1.4,"cl_trend":"down","cx_trend":"up","red_flags":[],"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":1}},
    {"group":"资源材料","industry":"稀土","score":0,"rev_avg_yoy":2.7,"np_avg_yoy":28.0,"latest_gm":11.4,"gm_change":-4.8,"cl_trend":"down","cx_trend":"down","red_flags":["订单+资本开支双收缩"],"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"合同负债":0,"资本开支":0}},
]

STARS = {5:'★★★★★',4:'★★★★',3:'★★★',2:'★★',1:'★',0:'—'}

def verdict(s):
    if s>=4: return '强景气'
    if s==3: return '温和景气'
    if s==2: return '景气一般'
    return '景气偏弱'

def fmt_pct(v):
    if v is None: return 'N/A'
    return f"{'▲' if v>0 else '▼'}{abs(v):.1f}%"

def cell(t,bold=False):
    r=[{"type":"text","text":{"content":str(t)}}]
    if bold: r[0]["annotations"]={"bold":True}
    return r

def tr(cells): return {"object":"block","type":"table_row","table_row":{"cells":cells}}
def rich(t,bold=False): r={"type":"text","text":{"content":t}}; r.update({"annotations":{"bold":bold}} if bold else {}); return r
def h2(t): return {"object":"block","type":"heading_2","heading_2":{"rich_text":[rich(t)]}}
def h3(t): return {"object":"block","type":"heading_3","heading_3":{"rich_text":[rich(t)]}}
def para(t): return {"object":"block","type":"paragraph","paragraph":{"rich_text":[rich(t)]}}
def blt(t): return {"object":"block","type":"bulleted_list_item","bulleted_list_item":{"rich_text":[rich(t)]}}
def div(): return {"object":"block","type":"divider","divider":{}}

def make_table(results, width, header_cells, row_fn):
    rows=[tr(header_cells)]
    for r in results: rows.append(tr(row_fn(r)))
    return {"object":"block","type":"table","table":{"table_width":width,"has_column_header":True,"has_row_header":False,"children":rows}}

def ranking_row(r):
    gm=f"{r['latest_gm']:.1f}%" if r['latest_gm'] else 'N/A'
    gmc=f"{r['gm_change']:+.1f}pct" if r['gm_change'] else 'N/A'
    return [cell(r['group']),cell(r['industry']),cell(f"{r['score']}/5 {STARS.get(r['score'],'—')}"),
            cell(fmt_pct(r['rev_avg_yoy'])),cell(fmt_pct(r['np_avg_yoy'])),
            cell(gm),cell(gmc),cell(verdict(r['score'])),
            cell(' / '.join(r['red_flags']) if r['red_flags'] else '')]

def indicator_row(r):
    sc=r['scores']
    return [cell(r['industry']),
            cell('[+]' if sc['营收增速'] else '[ ]'),cell('[+]' if sc['利润增速'] else '[ ]'),
            cell('[+]' if sc['毛利率'] else '[ ]'),cell('[+]' if sc['合同负债'] else '[ ]'),
            cell('[+]' if sc['资本开支'] else '[ ]')]

def append_blocks(blocks):
    url=f"https://api.notion.com/v1/blocks/{PAGE_ID}/children"
    for i in range(0,len(blocks),100):
        body=json.dumps({"children":blocks[i:i+100]},ensure_ascii=False)
        resp=requests.patch(url,headers=HEADERS,data=body.encode('utf-8'))
        if not resp.ok:
            print(f"[ERROR] {resp.status_code}: {resp.text[:300]}")
            return False
    return True

ranked = sorted(ALL_RESULTS, key=lambda x:(x['score'],x['rev_avg_yoy'] or 0), reverse=True)
growth = [r for r in ranked if r['score']>=3]
danger = [r for r in ranked if r['score']<=1 and r['red_flags']]
ai_results = [r for r in ranked if r['group']=='AI基建']
res_results = [r for r in ranked if r['group']=='资源材料']

header_rank = [cell('分组',True),cell('行业',True),cell('评分',True),cell('营收均增',True),
               cell('利润均增',True),cell('最新毛利率',True),cell('毛利率变化',True),cell('景气判断',True),cell('红旗',True)]
header_ind  = [cell('行业',True),cell('营收',True),cell('利润',True),cell('毛利率',True),cell('合同负债',True),cell('资本开支',True)]

blocks=[
    div(),
    h2("AI算力 + 稀土贵金属 + 机器人  综合扫描  2026-05-08"),
    para(f"共扫描 {len(ALL_RESULTS)} 个行业 | 5大指标满分5分 | 数据来源：akshare"),
    div(),

    h3("一、全行业景气度排名"),
    make_table(ranked, 9, header_rank, ranking_row),
    div(),

    h3("二、五大指标明细"),
    para("AI基建产业链"),
    make_table(ai_results, 6, header_ind, indicator_row),
    para("资源 / 材料 / 机器人"),
    make_table(res_results, 6, header_ind, indicator_row),
    div(),

    h3("三、增长型黑洞（评分 >= 3）"),
]

for r in growth:
    note = f"  [!]{' / '.join(r['red_flags'])}" if r['red_flags'] else ''
    blocks.append(blt(
        f"【{r['score']}/5】{r['industry']}  "
        f"营收{fmt_pct(r['rev_avg_yoy'])}  利润{fmt_pct(r['np_avg_yoy'])}  "
        f"毛利率{r['latest_gm']:.1f}%({r['gm_change']:+.1f}pct){note}"
    ))
if not growth:
    blocks.append(blt("无"))

blocks.append(h3("四、死亡型黑洞（评分<=1 且有红旗）"))
for r in danger:
    blocks.append(blt(f"【{r['score']}/5】{r['industry']}  红旗：{' / '.join(r['red_flags'])}"))

blocks += [
    div(),
    h3("五、核心解读"),
    blt("贵金属 5/5 满分：全球央行持续购金+避险需求+金价创历史新高，是本次扫描唯一纯强景气行业"),
    blt("光学光电子（CPO/光模块）3/5：毛利率+5.3pct+订单+资本开支三项积极，利润下滑来自A股样本偏差（低市净率筛选漏掉中际旭创等龙头），需单独深挖"),
    blt("A股半导体产业链普遍1-2分：定价权在上游（ASML/台积电/美光），A股公司多为价格跟随者，营收扩张但毛利率承压"),
    blt("半导体材料：营收+21%但毛利率-12.8pct，典型的「国产替代抢份额、但以价换量」，利润含金量低"),
    blt("稀土0/5：价格长期受压，双收缩红旗，股价炒概念时需回避基本面陷阱"),
    blt("机器人2/5：订单+资本开支积极，但行业整体仍大幅亏损（-130%），属于早期布局期，不宜用景气度框架衡量"),
    blt("存储/算力板块A股无独立对应：核心资产在美股（Micron/SK海力士/NVIDIA），A股只能通过供应链间接受益"),
]

print(f"推送 {len(blocks)} 个块...")
ok = append_blocks(blocks)
print("[OK] 成功" if ok else "[FAIL] 失败")
