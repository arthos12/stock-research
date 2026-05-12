#!/usr/bin/env python3
"""推送美股产业扫描结果到 Notion"""
import sys, io, json, requests
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, 'D:/project')
from stocks_config import NOTION_TOKEN

PAGE_ID = "359608063a3b809e96dfffbeaf2c74d4"
HEADERS = {"Authorization": f"Bearer {NOTION_TOKEN}", "Content-Type": "application/json", "Notion-Version": "2022-06-28"}

RESULTS = [
    {"sector":"贵金属","desc":"黄金/白银矿企","score":5,"rev_avg":22.3,"ni_avg":5256.4,"latest_gm":44.9,"gm_change":20.5,"cx_trend":"up","red_flags":[],"tickers":["NEM","GOLD","WPM","AEM"],"scores":{"营收增速":1,"利润增速":1,"毛利率":1,"资本开支":1,"利润质量":1}},
    {"sector":"AI算力芯片","desc":"GPU/AI加速器/推理芯片","score":4,"rev_avg":71.0,"ni_avg":188.2,"latest_gm":71.1,"gm_change":22.6,"cx_trend":"down","red_flags":[],"tickers":["NVDA","AMD","INTC","QCOM"],"scores":{"营收增速":1,"利润增速":1,"毛利率":1,"资本开支":0,"利润质量":1}},
    {"sector":"云计算算力","desc":"超大规模数据中心运营商","score":4,"rev_avg":13.0,"ni_avg":34.9,"latest_gm":65.2,"gm_change":3.7,"cx_trend":"up","red_flags":[],"tickers":["MSFT","AMZN","GOOGL","META"],"scores":{"营收增速":0,"利润增速":1,"毛利率":1,"资本开支":1,"利润质量":1}},
    {"sector":"机器人","desc":"工业机器人/人形机器人","score":3,"rev_avg":12.4,"ni_avg":18.9,"latest_gm":62.1,"gm_change":-1.2,"cx_trend":"up","red_flags":[],"tickers":["FANUC","ISRG","ABB","TER"],"scores":{"营收增速":0,"利润增速":1,"毛利率":0,"资本开支":1,"利润质量":1}},
    {"sector":"存储","desc":"DRAM/NAND/HBM","score":3,"rev_avg":8.9,"ni_avg":478.6,"latest_gm":40.3,"gm_change":0.5,"cx_trend":"up","red_flags":[],"tickers":["MU","WDC","STX"],"scores":{"营收增速":0,"利润增速":1,"毛利率":0,"资本开支":1,"利润质量":1}},
    {"sector":"半导体设备","desc":"光刻/刻蚀/沉积设备","score":3,"rev_avg":4.3,"ni_avg":4.6,"latest_gm":52.0,"gm_change":0.3,"cx_trend":"up","red_flags":[],"tickers":["AMAT","LRCX","KLAC","ONTO"],"scores":{"营收增速":0,"利润增速":1,"毛利率":0,"资本开支":1,"利润质量":1}},
    {"sector":"CPO光模块","desc":"光互联/共封装光学","score":2,"rev_avg":16.1,"ni_avg":-53.0,"latest_gm":31.6,"gm_change":-10.5,"cx_trend":"up","red_flags":["毛利率累计下降超8pct","利润持续大幅恶化"],"tickers":["COHR","LITE"],"scores":{"营收增速":1,"利润增速":0,"毛利率":0,"资本开支":1,"利润质量":0}},
    {"sector":"芯片设计","desc":"模拟/混合信号/网络芯片","score":1,"rev_avg":-12.0,"ni_avg":1.0,"latest_gm":51.0,"gm_change":-12.7,"cx_trend":"down","red_flags":["毛利率累计下降超8pct"],"tickers":["AVGO","MRVL","TXN","ADI"],"scores":{"营收增速":0,"利润增速":0,"毛利率":0,"资本开支":0,"利润质量":1}},
]

STARS = {5:'★★★★★',4:'★★★★',3:'★★★',2:'★★',1:'★',0:'—'}
def verdict(s):
    if s>=4: return '强景气'
    if s==3: return '温和景气'
    if s==2: return '景气一般'
    return '景气偏弱'
def fp(v):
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

def rank_table(results):
    hdr=tr([cell("产业",True),cell("细分",True),cell("评分",True),cell("营收均增",True),cell("利润均增",True),cell("最新毛利率",True),cell("毛利率变化",True),cell("景气判断",True),cell("代表公司",True)])
    rows=[hdr]
    for r in results:
        gm=f"{r['latest_gm']:.1f}%" if r['latest_gm'] else 'N/A'
        gmc=f"{r['gm_change']:+.1f}pct" if r['gm_change'] else 'N/A'
        rows.append(tr([cell(r['sector']),cell(r['desc']),cell(f"{r['score']}/5 {STARS.get(r['score'],'—')}"),cell(fp(r['rev_avg'])),cell(fp(r['ni_avg'])),cell(gm),cell(gmc),cell(verdict(r['score'])),cell(' '.join(r['tickers'][:3]))]))
    return {"object":"block","type":"table","table":{"table_width":9,"has_column_header":True,"has_row_header":False,"children":rows}}

def ind_table(results):
    hdr=tr([cell("产业",True),cell("营收",True),cell("利润",True),cell("毛利率",True),cell("资本开支",True),cell("利润质量",True),cell("红旗",True)])
    rows=[hdr]
    for r in results:
        sc=r['scores']
        rows.append(tr([cell(r['sector']),cell("[+]" if sc['营收增速'] else "[ ]"),cell("[+]" if sc['利润增速'] else "[ ]"),cell("[+]" if sc['毛利率'] else "[ ]"),cell("[+]" if sc['资本开支'] else "[ ]"),cell("[+]" if sc['利润质量'] else "[ ]"),cell(' / '.join(r['red_flags']) if r['red_flags'] else '')]))
    return {"object":"block","type":"table","table":{"table_width":7,"has_column_header":True,"has_row_header":False,"children":rows}}

def append_blocks(blocks):
    url=f"https://api.notion.com/v1/blocks/{PAGE_ID}/children"
    for i in range(0,len(blocks),100):
        body=json.dumps({"children":blocks[i:i+100]},ensure_ascii=False)
        resp=requests.patch(url,headers=HEADERS,data=body.encode('utf-8'))
        if not resp.ok:
            print(f"[ERROR] {resp.status_code}: {resp.text[:300]}")
            return False
    return True

growth=[r for r in RESULTS if r['score']>=3]
danger=[r for r in RESULTS if r['score']<=1 and r['red_flags']]

blocks=[
    div(),
    h2("美股产业宏观扫描  2026-05-08"),
    para("数据来源：yfinance | 5大指标 | 覆盖：存储 / AI算力芯片 / 云计算 / CPO光模块 / 半导体设备 / 芯片设计 / 机器人 / 贵金属"),
    div(),
    h3("一、景气度排名"),
    rank_table(RESULTS),
    div(),
    h3("二、五大指标明细"),
    ind_table(RESULTS),
    div(),
    h3("三、增长型黑洞（评分>=3）"),
]
for r in growth:
    note=f"  [!]{' / '.join(r['red_flags'])}" if r['red_flags'] else ''
    blocks.append(blt(f"【{r['score']}/5 {STARS[r['score']]}】{r['sector']}（{r['desc']}）  营收{fp(r['rev_avg'])}  利润{fp(r['ni_avg'])}  毛利率{r['latest_gm']:.1f}%  代表：{' '.join(r['tickers'][:3])}{note}"))

blocks.append(h3("四、核心解读"))
blocks+=[
    blt("AI算力芯片 4/5：NVDA营收均增71%、毛利率71%，INTC拖累了组合均值，实际NVDA单股超过5/5——是美股最纯粹的增长型黑洞"),
    blt("云计算算力 4/5：MSFT/AMZN/GOOGL/META毛利率65%+持续上升，资本开支爆增（就是在买算力），利润质量极高"),
    blt("存储 3/5：MU利润从深度亏损恢复至正，均增478%。HBM供不应求，毛利率已从-9%回升至40%。这就是Micron创新高的财务依据"),
    blt("CPO光模块 2/5：营收增速强劲(+16%)，但Coherent等公司整合期亏损拖累，红旗来自财务整合而非需求问题——需结合订单单独判断"),
    blt("芯片设计 1/5：AVGO/TXN/ADI等模拟/混合信号芯片受下游工业/汽车需求放缓拖累，毛利率-12.7pct是真实的定价权削弱"),
    blt("结论：资金流向清晰——超大规模云厂商(买算力)→NVIDIA(卖GPU)→美光(HBM/DRAM)→半导体设备(建产能)。这是当前最清晰的产业链利润流转路径"),
]

if danger:
    blocks.append(h3("五、死亡型黑洞"))
    for r in danger:
        blocks.append(blt(f"【{r['score']}/5】{r['sector']}  红旗：{' / '.join(r['red_flags'])}"))

print(f"推送 {len(blocks)} 个块...")
ok=append_blocks(blocks)
print("[OK] 成功" if ok else "[FAIL] 失败")
