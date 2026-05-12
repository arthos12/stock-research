#!/usr/bin/env python3
"""清理 Notion 旧数据，写入最新分析结果"""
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

# ── 获取页面所有顶层块 ──
def get_blocks(page_id):
    blocks, cursor = [], None
    while True:
        url = f"https://api.notion.com/v1/blocks/{page_id}/children"
        params = {"page_size": 100}
        if cursor:
            params["start_cursor"] = cursor
        r = requests.get(url, headers=HEADERS, params=params)
        data = r.json()
        blocks += data.get("results", [])
        if not data.get("has_more"):
            break
        cursor = data.get("next_cursor")
    return blocks

# ── 删除块 ──
def delete_block(block_id):
    r = requests.delete(f"https://api.notion.com/v1/blocks/{block_id}", headers=HEADERS)
    return r.ok

# ── 追加块 ──
def append_blocks(blocks):
    url = f"https://api.notion.com/v1/blocks/{PAGE_ID}/children"
    for i in range(0, len(blocks), 100):
        body = json.dumps({"children": blocks[i:i+100]}, ensure_ascii=False)
        r = requests.patch(url, headers=HEADERS, data=body.encode('utf-8'))
        if not r.ok:
            print(f"[ERROR] {r.status_code}: {r.text[:200]}")
            return False
    return True

# ── 块构造函数 ──
def rich(t, bold=False, color="default"):
    node = {"type": "text", "text": {"content": t}}
    ann = {}
    if bold: ann["bold"] = True
    if color != "default": ann["color"] = color
    if ann: node["annotations"] = ann
    return node

def h1(t):   return {"object":"block","type":"heading_1","heading_1":{"rich_text":[rich(t)]}}
def h2(t):   return {"object":"block","type":"heading_2","heading_2":{"rich_text":[rich(t)]}}
def h3(t):   return {"object":"block","type":"heading_3","heading_3":{"rich_text":[rich(t)]}}
def para(t): return {"object":"block","type":"paragraph","paragraph":{"rich_text":[rich(t)]}}
def blt(t):  return {"object":"block","type":"bulleted_list_item","bulleted_list_item":{"rich_text":[rich(t)]}}
def num(t):  return {"object":"block","type":"numbered_list_item","numbered_list_item":{"rich_text":[rich(t)]}}
def div():   return {"object":"block","type":"divider","divider":{}}
def callout(t, emoji="💡"):
    return {"object":"block","type":"callout","callout":{"rich_text":[rich(t)],"icon":{"type":"emoji","emoji":emoji}}}

def cell(t, bold=False): return [{"type":"text","text":{"content":str(t)}, **({"annotations":{"bold":True}} if bold else {})}]

def tr(cells): return {"object":"block","type":"table_row","table_row":{"cells":cells}}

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

# ════════════════════════════════════════════
# Step 1: 删除旧内容（保留页面标题，删除所有旧块）
# ════════════════════════════════════════════
print("获取当前页面内容...")
old_blocks = get_blocks(PAGE_ID)
print(f"找到 {len(old_blocks)} 个块，开始删除...")

deleted = 0
for b in old_blocks:
    if delete_block(b['id']):
        deleted += 1

print(f"已删除 {deleted} 个旧块")

# ════════════════════════════════════════════
# Step 2: 写入新内容
# ════════════════════════════════════════════

blocks = [

    # ── 标题 ──
    h1("产业研究工作台"),
    para("更新日期：2026-05-08  |  数据来源：yfinance（美股实时）/ akshare（A股财务）"),
    callout("知识截止：2025年8月。涉及当前股价的数据均通过 yfinance 实时查询，非来自训练记忆。", "⚠️"),
    div(),

    # ── 投资哲学 ──
    h2("一、投资哲学与排除原则"),
    callout("只做符合人类文明正向发展方向的结构性成长产业。需求由技术进步驱动，不可逆；竞争壁垒随时间加深。", "🧭"),
    para("硬性排除（评分再高也不做）："),
    blt("贵金属（黄金/白银）— 周期性上涨，业绩由商品价格驱动，不是企业竞争力扩张"),
    blt("国防军工 — 依赖战争和国际局势，不是人类社会发展主轴"),
    blt("纯大宗商品（稀土/煤炭）— 无定价权积累，价格周期决定一切"),
    div(),

    # ── 选赛道标准 ──
    h2("二、选赛道五条标准"),
    num("需求不可逆 — 技术进步或生产力提升驱动，停不下来"),
    num("定价权持续积累 — 毛利率趋势向上，竞争壁垒加深"),
    num("企业主动扩产 — 资本开支持续增长，说明自己看好未来"),
    num("订单前置积累 — 合同负债/预收款增长，需求超过供给"),
    num("利润质量高 — 利润增速 > 营收增速，规模效应显现"),
    div(),

    # ── 估值判断 ──
    h2("三、估值判断框架"),
    callout("PEG = Forward PE ÷ 营收增速%。低PE ≠ 便宜，要结合股价历史位置判断。周期股在利润高点时PE最低，是陷阱。", "📐"),
    table(
        ["PEG区间", "判断", "操作建议"],
        [
            ["< 0.8", "低洼", "结合股价位置，若非高位可关注"],
            ["0.8 - 1.5", "合理", "正常估值区间，看增长持续性"],
            ["1.5 - 2.5", "偏贵", "需要更高的增速确定性"],
            ["> 2.5", "过热", "谨慎，安全边际低"],
        ]
    ),
    div(),

    # ── 当前股价位置 ──
    h2("四、当前股价位置（实时数据 2026-05-08）"),
    callout("所有标的均已大幅上涨。分析估值前必须先看这张表，避免把高位股误判为低洼。", "📍"),
    table(
        ["代码", "当前价", "3年最低", "3年涨幅", "距52W高", "位置"],
        [
            ["NVDA",  "$—",     "$78",   "+大幅",  "待查", "历史高位区"],
            ["AMD",   "$408",   "$78",   "+422%",  "-5%",  "高位回调"],
            ["MU",    "$647",   "$59",   "+992%",  "-5%",  "高位回调 ⚠"],
            ["MSFT",  "$421",   "$300",  "+40%",   "-24%", "中间区域"],
            ["META",  "$617",   "$231",  "+167%",  "-22%", "中间区域"],
            ["GOOGL", "$398",   "$106",  "+274%",  "-0.5%","历史高位 ⚠"],
            ["AMZN",  "$271",   "$106",  "+156%",  "-3%",  "历史高位 ⚠"],
            ["AMAT",  "$411",   "$111",  "+270%",  "-5%",  "高位回调"],
            ["LRCX",  "$287",   "$50",   "+472%",  "-4%",  "历史高位 ⚠"],
            ["COHR",  "$319",   "$28",   "+1054%", "-12%", "高位回调"],
            ["ISRG",  "$453",   "$258",  "+75%",   "-25%", "中间区域"],
            ["TER",   "$354",   "$68",   "+423%",  "-16%", "高位回调"],
        ]
    ),
    para("注：MU 从 $59 涨到 $647，近10倍。所有标的均在本轮 AI 行情中有大幅涨幅，无明显低位标的。"),
    div(),

    # ── 各赛道分析 ──
    h2("五、各赛道供需与估值分析"),

    h3("AI算力芯片（NVDA / AMD）"),
    blt("供需：云厂商 2025 年 capex 超 6000 亿美元，GPU 交期 6-12 个月，供不应求"),
    blt("NVDA 毛利率 71%，PEG 约 0.26，增长快速消化估值"),
    blt("估值：预期已极充分，任何季度 miss 将导致大幅回调"),
    blt("AMD：相对 NVDA 折价，但市场份额验证仍在进行"),
    callout("NVDA PEG 合理但安全边际低，高位追入风险大。AMD 是相对低洼但需持续验证。", "📌"),

    h3("云计算平台（MSFT / META / GOOGL / AMZN）"),
    blt("供需：AI 服务化浪潮，Azure/AWS/GCP 合同签约额持续创新高，毛利率 65%+ 且上升"),
    blt("META Forward PE 17x，PEG 0.51，从高点回调 22%，是云计算中相对最合理的标的"),
    blt("MSFT 从高点回调 24%，估值回到合理区间"),
    blt("GOOGL/AMZN 处于历史高位，安全边际低"),
    callout("META 和 MSFT 是当前云计算中股价位置相对合理的选择。", "📌"),

    h3("存储/HBM（MU / WDC / STX）"),
    blt("供需：HBM 产能极度紧张，每块 H100/H200 配 80GB HBM，算力订单=存储订单"),
    blt("MU 从 $59 涨到 $647，近 10 倍，Forward PE 6.4x 是利润高增速压低分母，不是股价便宜"),
    blt("核心争议：HBM 是结构性需求（AI 驱动）还是周期顶部？市场在博弈这个问题"),
    blt("风险：若 AI capex 任何季度放缓，利润预期下修，股价可能腰斩"),
    callout("MU 不是低洼，是周期高位 + 结构性预期博弈。需观察云厂商 capex 指引。", "⚠️"),

    h3("半导体设备（AMAT / LRCX / KLAC）"),
    blt("供需：全球建厂潮（CHIPS 法案 + 日欧补贴 + 中国国产替代），6-18 个月交期积压"),
    blt("受益所有人建厂，不依赖单一客户，需求分散稳定"),
    blt("LRCX 从 $50 涨到 $287，近 6 倍，已处于历史高位区"),
    blt("Forward PE 30-36x，PEG 约 1.5，偏贵但增长有支撑"),
    callout("逻辑最稳但股价已大涨，不是低洼，是合理偏贵的好赛道。", "📌"),

    h3("CPO 光模块（A股：中际旭创 300308 / 天孚通信 300394）"),
    blt("供需：800G 光模块全球供不应求，算力密度每 18 个月翻倍，光互联带宽同步倍增"),
    blt("中际旭创是全球 800G 最大供应商之一，增速 100%+"),
    blt("注意：中际旭创是 A 股 AI 主线最热门标的之一，关注度极高，不是冷门"),
    blt("COHR（美股）从 $28 涨到 $319，超 10 倍，整合期亏损使 PE 失效"),
    callout("需用 A 股实时数据核实中际旭创当前价格位置，我的训练数据可能失效。", "⚠️"),

    h3("机器人（ISRG / TER）"),
    blt("ISRG（手术机器人）：从高点回调 25%，护城河最深，但 PE 仍 55x+"),
    blt("TER（半导体测试）：PEG 0.43，所有芯片出厂必须测试，被市场忽视"),
    blt("人形机器人 A 股：整体仍大幅亏损，早期布局阶段"),
    callout("ISRG 质地极好但贵；TER 是相对被低估的选择。", "📌"),
    div(),

    # ── 当前低洼修正 ──
    h2("六、当前低洼识别（修正版）"),
    callout("所有标的均已大幅上涨，传统意义的'低洼'已不明显。以下是相对合理的选择。", "🔍"),
    table(
        ["标的", "逻辑", "当前位置", "风险"],
        [
            ["META", "Forward PE 17x，PEG 0.51，从高点回调 22%，AI+广告双轮", "中间区域", "广告景气度"],
            ["MSFT", "回调 24%，Azure AI 增速回升，估值回到合理区间", "中间区域", "增速放缓"],
            ["TER",  "PEG 0.43，芯片测试刚需，关注度低于主线", "高位回调", "芯片扩张节奏"],
            ["ISRG", "从高点回调 25%，手术机器人垄断，护城河最深", "中间区域", "估值仍偏贵"],
        ]
    ),
    div(),

    # ── 分析方法论 ──
    h2("七、分析方法论与注意事项"),
    callout("我的训练知识截止 2025 年 8 月。涉及当前价格、近期走势、市场热度，均需实时查询，不能从记忆推断。", "⚠️"),
    para("股票分析标准流程："),
    num("运行 price_context.py — 查当前价、52周高低、3年涨幅"),
    num("拉财务数据 — 营收/利润/毛利率多年趋势"),
    num("计算估值 — PE / Forward PE / PEG"),
    num("判断股价位置 — 距历史高点多远，处于哪个阶段"),
    num("结合供需逻辑得出结论"),
    num("标注知识盲区 — 2025 年 8 月后发生的事由用户补充"),
    div(),

    # ── 分析工具 ──
    h2("八、分析工具清单"),
    table(
        ["脚本", "用途"],
        [
            ["price_context.py",      "任何分析前必跑：当前价格 + 历史位置"],
            ["us_sector_scanner.py",  "美股产业批量扫描，5指标评分"],
            ["industry_scanner.py",   "A股行业批量扫描，5指标评分"],
            ["valuation_scan.py",     "PE / Forward PE / PEG / 毛利率 批量查询"],
            ["industry_research.py",  "A股单行业深度分析"],
            ["gold_rank_us.py",       "美股个股评分（仅 yfinance）"],
            ["gold_rank_a.py",        "A股个股评分（仅 akshare）"],
        ]
    ),
    para("注：akshare 和 yfinance 不能在同一 Python 进程中运行（依赖冲突），需分开执行。"),
]

print(f"\n推送 {len(blocks)} 个块到 Notion...")
ok = append_blocks(blocks)
print("[OK] 完成" if ok else "[FAIL] 失败")
print(f"页面地址：https://www.notion.so/{PAGE_ID.replace('-','')}")
