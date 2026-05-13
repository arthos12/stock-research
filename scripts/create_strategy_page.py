"""
把 industry_strategy.md v2.0 创建为 Notion 页面
父页面：Invest（33d608063a3b80cbaff9fe0a96318661）
"""
import sys, os, requests, time
sys.path.insert(0, "D:/project")
from stocks_config import NOTION_TOKEN as TOKEN
PARENT  = "33d608063a3b80cbaff9fe0a96318661"
API     = "https://api.notion.com/v1"
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Notion-Version": "2022-06-28",
    "Content-Type": "application/json",
}

def post(path, body):
    r = requests.post(f"{API}{path}", headers=HEADERS, json=body)
    r.raise_for_status()
    return r.json()

def patch(path, body):
    r = requests.patch(f"{API}{path}", headers=HEADERS, json=body)
    r.raise_for_status()
    return r.json()

# ── 块构造函数 ──

def t(content, bold=False, code=False):
    obj = {"type": "text", "text": {"content": content}}
    if bold or code:
        obj["annotations"] = {}
        if bold: obj["annotations"]["bold"] = True
        if code: obj["annotations"]["code"] = True
    return obj

def h1(s):   return {"object":"block","type":"heading_1","heading_1":{"rich_text":[t(s)]}}
def h2(s):   return {"object":"block","type":"heading_2","heading_2":{"rich_text":[t(s)]}}
def h3(s):   return {"object":"block","type":"heading_3","heading_3":{"rich_text":[t(s)]}}
def div():   return {"object":"block","type":"divider","divider":{}}
def para(*parts):   return {"object":"block","type":"paragraph","paragraph":{"rich_text":list(parts)}}
def bul(*parts):    return {"object":"block","type":"bulleted_list_item","bulleted_list_item":{"rich_text":list(parts)}}
def num(*parts):    return {"object":"block","type":"numbered_list_item","numbered_list_item":{"rich_text":list(parts)}}

def code_block(s, lang="plain text"):
    return {"object":"block","type":"code","code":{"rich_text":[t(s)],"language":lang}}

def callout(s, emoji="💡"):
    return {"object":"block","type":"callout","callout":{"rich_text":[t(s)],"icon":{"type":"emoji","emoji":emoji}}}

def table(headers, rows):
    width = len(headers)
    all_rows = [headers] + rows
    row_blocks = [
        {"type":"table_row","table_row":{"cells":[[t(cell)] for cell in row]}}
        for row in all_rows
    ]
    return {
        "object":"block","type":"table",
        "table":{"table_width":width,"has_column_header":True,"has_row_header":False,"children":row_blocks}
    }

def send(pid, blocks):
    for i in range(0, len(blocks), 15):
        patch(f"/blocks/{pid}/children", {"children": blocks[i:i+15]})
        time.sleep(0.4)

# ══════════════════════════════
# 创建页面
# ══════════════════════════════
print("创建页面...")
page = post("/pages", {
    "parent": {"page_id": PARENT},
    "icon": {"type": "emoji", "emoji": "📋"},
    "properties": {
        "title": {"title": [{"type":"text","text":{"content":"产业调研策略 v2.0"}}]}
    }
})
pid = page["id"]
print(f"页面 ID：{pid}")
print(f"链接：{page.get('url','')}\n")

# ══════════════════════════════
# 核心原则 + 四层框架
# ══════════════════════════════
print("写入：框架总览...")
send(pid, [
    para(t("策略文档 v2.0  ·  对应脚本：", False), t("industry_research.py", True)),
    div(),
    h2("核心原则"),
    para(t("看实体经济信号，不看市场价格信号。", bold=True)),
    para(t("股票资金流入流出是短期行情工具，不能判断产业真实增长。"
           "真正的产业增长体现在：订单积累、收入扩张、定价权增强、企业愿意大规模扩产。")),
    div(),
    h2("分析框架：四个层次"),
    code_block(
        "第一层：宏观产业扫描        哪些大产业业务量最大、增速最快？\n"
        "         ↓\n"
        "第二层：产业链利润流转       资金从哪里流向哪里？谁是核心枢纽？\n"
        "         ↓\n"
        "第三层：单行业景气度         五大指标评分，确认真实增长\n"
        "         ↓\n"
        "第四层：个股选择             TradingAgents 8角色分析"
    ),
    callout("这四层必须从上往下走。跳过宏观扫描直接选股，是大多数人亏钱的原因。", "⚠️"),
])

# ══════════════════════════════
# 第一层：宏观产业扫描
# ══════════════════════════════
print("写入：第一层 宏观产业扫描...")
send(pid, [
    div(),
    h2("第一层：宏观产业扫描"),
    para(t("目标：找出哪些大产业正在吸纳最多业务和资金", bold=True)),
    h3("看什么数据"),
    table(
        ["指标", "含义", "数据来源"],
        [
            ["行业总营收规模",    "业务量大小，资金流过的总量",    "申万行业财务聚合"],
            ["营收增速（近3年 CAGR）", "产业是在扩张还是收缩",   "同花顺财务摘要"],
            ["行业净利润总量",    "利润池大小",                   "申万行业财务聚合"],
            ["资本开支总量",      "企业集体对未来的投票",          "现金流量表聚合"],
            ["PMI 新订单分项",   "宏观层面的需求信号",            "国家统计局"],
        ]
    ),
    h3("增长型黑洞的宏观特征"),
    bul(t("行业总营收近3年 CAGR > 15%")),
    bul(t("利润增速 > 营收增速（价值在积累）")),
    bul(t("全行业资本开支连续增长（集体看好未来）")),
    bul(t("PMI 新订单持续高于 50（需求端健康）")),
    h3("死亡型黑洞的宏观特征"),
    bul(t("营收增速持续下滑或为负")),
    bul(t("利润增速远落后于营收（价格战侵蚀利润）")),
    bul(t("资本开支在缩减（企业不愿再投入）")),
])

# ══════════════════════════════
# 第二层：产业链利润流转
# ══════════════════════════════
print("写入：第二层 产业链利润流转...")
send(pid, [
    div(),
    h2("第二层：产业链利润流转"),
    para(t("目标：找出产业内哪个环节利润最厚，资金在哪里集聚", bold=True)),
    h3("产业链标准结构"),
    code_block(
        "资源/原材料层          中间制造层          系统集成/平台层          终端应用层\n"
        "（毛利率通常低）       （毛利率居中）       （毛利率最高）           （差异化大）\n"
        "价格跟随大宗商品        技术壁垒决定利润     掌握标准和接口           直面终端客户\n\n"
        "例：AI 产业链\n"
        "GPU/芯片(NVIDIA ~70%) → 服务器组装(~10%) → 云平台(AWS ~30%) → AI 应用\n"
        "核心枢纽：芯片设计（全球唯一，GPU 技术壁垒）"
    ),
    h3("核心枢纽判断标准"),
])
send(pid, [
    table(
        ["判断条件", "具体标准"],
        [
            ["毛利率最高",   "高于产业链平均 10pct 以上"],
            ["难以替代",    "技术壁垒 / 资质壁垒 / 规模壁垒"],
            ["产能被提前锁定","交货期明显拉长，合同负债快速增加"],
            ["上下游双向依赖","多个上游和下游都离不开它"],
        ]
    ),
    h3("资金流转信号"),
    table(
        ["现象", "含义"],
        [
            ["上游企业现金流改善、应收账款减少", "下游大量采购并主动付款，产业在扩张"],
            ["下游企业预付款/合同负债增加",      "担心产能紧张，主动锁定供应"],
            ["中间层毛利率被压缩",               "上游涨价+下游压价，中间商地位最弱"],
            ["平台/集成层毛利率持续提升",         "平台效应显现，定价权越来越强"],
        ]
    ),
    h3("产业链扫描步骤"),
    num(t("定位产业链全图"), t("：从原材料到终端用户，列出所有环节")),
    num(t("找各环节代表公司"), t("：A股/美股各找2-3家")),
    num(t("对比各环节毛利率和营收增速"), t("：毛利率最高=当前利润核心，增速最快=下一个利润核心")),
    num(t("看资金在哪里集聚"), t("：合同负债和资本开支增长最猛的环节")),
    num(t("判断核心枢纽"), t("：满足毛利率高+难替代+被提前锁定 3条即为核心")),
    h3("典型案例：三大产业链利润分布"),
    code_block(
        "【AI 算力链】\n"
        "芯片设计(70%) > 晶圆代工(53%) > 云平台(30%) > 服务器组装(10%)\n"
        "→ 核心枢纽：芯片设计（NVIDIA），资金从云厂商流向芯片，再到台积电\n\n"
        "【新能源车链】\n"
        "2022前：锂矿暴利（核心枢纽在资源层）\n"
        "2023后：产能过剩，利润向整车转移，比亚迪受益\n"
        "→ 利润枢纽会随供需变化转移\n\n"
        "【机器人链（早期）】\n"
        "减速器/电机/传感器 → 关节模组 → 本体 → 系统集成\n"
        "→ 当前核心：上游零部件（产能刚建，紧缺）\n"
        "→ 未来核心：本体+操作系统（类似苹果在手机产业链中的位置）"
    ),
])

# ══════════════════════════════
# 第三层：五大指标
# ══════════════════════════════
print("写入：第三层 五大指标...")
send(pid, [
    div(),
    h2("第三层：单行业景气度（五大指标）"),
    para(t("完成前两层分析后，对具体行业做景气度评分", bold=True)),
    h3("指标1：合同负债 + 预收账款（最前瞻）"),
    para(t("客户已付钱但产品/服务还没交付的金额。这是"), t("最领先的订单信号", bold=True),
         t("——钱已到账，收入还未确认。")),
    table(
        ["信号", "判断标准"],
        [
            ["强增长",   "连续3年以上增长，且增速 > 20%"],
            ["温和增长", "稳定增长，增速 5-20%"],
            ["停滞/下降","订单没有积累，需求没有超过供给"],
        ]
    ),
    callout("现货交易模式（大宗商品现货）合同负债天然较小，需结合行业特点判断。", "⚠️"),
    h3("指标2：毛利率趋势（定价权）"),
    para(t("毛利率上升 = 有定价权 = 需求超过供给。毛利率下降 = 价格战 = 产能过剩。")),
    table(
        ["信号", "判断标准"],
        [
            ["强信号", "连续3年上升，每年提升 > 1个百分点"],
            ["中性",   "在 ±2% 范围内波动"],
            ["危险",   "连续3年下降，累计下降 > 5个百分点"],
        ]
    ),
    h3("指标3：营收增速持续性（规模扩张）"),
    para(t("单期高增长可能是低基数，需要看"), t("连续性", bold=True), t("。")),
    table(
        ["信号", "判断标准"],
        [
            ["强信号", "连续3年以上增速 > 15%，且在加速"],
            ["温和",   "稳定增长 5-15%"],
            ["弱信号", "增速下滑或负增长"],
        ]
    ),
    h3("指标4：资本开支趋势（扩产信心）"),
    para(t("企业愿意大规模建厂 = 对未来需求有信心。收缩 = 消化已有产能。")),
    table(
        ["信号", "判断标准"],
        [
            ["强信号", "连续3年增长，最新年度 capex > 营收的 10%"],
            ["中性",   "维持性投资，与折旧相当"],
            ["收缩",   "连续下降，企业在消化已有产能"],
        ]
    ),
    h3("指标5：净利润增速与质量"),
    bul(t("净利润增速 > 营收增速"), t(" → 规模效应显现，景气向上")),
    bul(t("净利润增速 < 营收增速"), t(" → 成本上涨或价格下降，景气减弱")),
    bul(t("净利润持续下降而营收稳定"), t(" → 产能过剩，价格战")),
])

# ══════════════════════════════
# 评分 + 红绿旗 + 数据规则 + 记录
# ══════════════════════════════
print("写入：评分与红绿旗...")
send(pid, [
    div(),
    h2("综合景气度评分（五大指标各1分，满分5分）"),
    table(
        ["分数", "景气度", "行动建议"],
        [
            ["4-5分", "强景气 ★★★", "增长型黑洞，重点研究标的"],
            ["3分",   "温和景气 ★★", "选龙头，避免跟风"],
            ["2分",   "景气一般 ★",  "观望，等待信号明朗"],
            ["0-1分", "景气偏弱",    "死亡型黑洞，回避"],
        ]
    ),
    div(),
    h2("红旗（立即警惕）"),
    bul(t("毛利率连续3年下降且累计超过 8 个百分点")),
    bul(t("营收增速连续2年为负")),
    bul(t("资本开支下降同时合同负债下降（双收缩）")),
    bul(t("净利润下降速度远快于营收")),
    h2("绿旗（值得深入研究）"),
    bul(t("合同负债连续增长且加速（订单超预期积累）")),
    bul(t("毛利率在行业整体承压时逆势上升（龙头定价权）")),
    bul(t("头部企业大额定增/发债用于扩产")),
    bul(t("资本开支高于折旧的 2 倍以上（激进扩张）")),
    bul(t("交货期明显拉长（供不应求的物理证据）")),
    div(),
    h2("数据采集规则"),
    table(
        ["参数", "默认值", "说明"],
        [
            ["分析公司数",   "行业前15家",      "按市净率筛选"],
            ["数据周期",     "近5年年报",        "季报噪声大，优先年报"],
            ["合同负债来源", "资产负债表（新浪）","新准则「合同负债」，旧准则「预收款项」"],
            ["资本开支来源", "现金流量表（新浪）","字段：购建固定资产…支付的现金"],
            ["营收/毛利率",  "同花顺财务摘要",   "含同比增速，直接可用"],
        ]
    ),
    div(),
    h2("策略迭代记录"),
    table(
        ["版本", "日期", "变更"],
        [
            ["v1.0", "2026-05-08", "初版：5大指标，5分制评分"],
            ["v2.0", "2026-05-08", "新增四层分析框架：宏观扫描→产业链利润流转→景气度→个股"],
        ]
    ),
])

print("\n完成！")
print(f"页面链接：{page.get('url','')}")
