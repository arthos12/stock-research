#!/usr/bin/env python3
"""估值分析报告：泡沫判断 + 低洼识别"""
import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

with open('D:/project/data/valuation_data.txt', encoding='utf-8-sig') as f:
    rows = json.load(f)

def fmt(v, fmt_str, suffix=''):
    if v is None: return 'N/A'
    try: return format(v, fmt_str) + suffix
    except: return 'N/A'

def bubble_tag(tk, pe_fwd, peg, gm, rev_growth, ev_ebitda):
    """简单泡沫评级：🔴过热 🟡偏贵 🟢合理 🔵低洼"""
    if pe_fwd is None: return '?'
    # 高增长赛道用 PEG 判断
    if peg is not None:
        if peg < 0.8:  return '蓝-低洼'
        if peg < 1.5:  return '绿-合理'
        if peg < 2.5:  return '黄-偏贵'
        return '红-过热'
    # 无增速时用绝对PE
    if pe_fwd < 15:  return '蓝-低洼'
    if pe_fwd < 25:  return '绿-合理'
    if pe_fwd < 40:  return '黄-偏贵'
    return '红-过热'

SECTOR_ORDER = ["AI算力芯片","云计算平台","存储HBM","半导体设备","CPO光模块","机器人"]

print()
print('=' * 108)
print('  结构性成长赛道  估值快照 + 泡沫判断  2026-05-08')
print('=' * 108)
print(f"  {'赛道':<10} {'代码':<6} {'市值B':>7} {'PE(当期)':>9} {'PE(远期)':>9} {'PEG':>6} {'EV/EBITDA':>10} {'毛利率':>7} {'营收增速':>9} {'估值状态'}")
print('  ' + '-' * 102)

sector_summary = {}
for sector in SECTOR_ORDER:
    sector_rows = [r for r in rows if r.get('sector') == sector and 'error' not in r]
    for r in sector_rows:
        pe_t = r.get('pe_trail')
        pe_f = r.get('pe_fwd')
        pg   = r.get('peg')
        gm   = r.get('gm')
        rg   = r.get('rev_growth')
        ev   = r.get('ev_ebitda')
        mc   = r.get('mktcap_b')
        tag  = bubble_tag(r['tk'], pe_f, pg, gm, rg, ev)

        print(f"  {sector:<10} {r['tk']:<6} "
              f"{fmt(mc,'.0f','B'):>7} "
              f"{fmt(pe_t,'.1f','x'):>9} "
              f"{fmt(pe_f,'.1f','x'):>9} "
              f"{fmt(pg,'.2f'):>6} "
              f"{fmt(ev,'.1f','x'):>10} "
              f"{fmt(gm,'.1f','%'):>7} "
              f"{fmt(rg,'+.1f','%'):>9}  "
              f"{tag}")

    if sector_rows:
        sector_summary[sector] = sector_rows

print()
print('=' * 108)
print('  供需关系 + 泡沫分析')
print('=' * 108)

analyses = [
    ("AI算力芯片", [
        "【供需】需求：全球云厂商2025年capex合计超6000亿美元，AI训练推理持续爆发。",
        "        供给：NVIDIA H100/H200产能受台积电CoWoS封装制约，GPU交期6-12个月，供不应求。",
        "        AMD MI300X追赶中但市占率仍低，INTC GPU几乎无份额。",
        "【估值】NVDA Forward PE约30-35x，PEG约0.5-0.8（增速抵消估值），FY26利润增速预期仍100%+。",
        "        AMD Forward PE约25-30x，相对NVDA折价明显但增长验证不足。",
        "        INTC持续亏损，不在讨论范围。",
        "【结论】NVDA估值看PEG合理，但预期已很充分。AMD是相对低洼但需验证。",
    ]),
    ("云计算平台", [
        "【供需】需求：企业AI化浪潮，Azure/AWS/GCP订单能见度高，合同签约额（RPO）持续创新高。",
        "        供给：三大云寡头，新进入者无法复制（基础设施+客户粘性）。",
        "        毛利率65%+且持续上升——定价权极强，AI服务比传统云服务单价高3-5倍。",
        "【估值】MSFT/GOOGL Forward PE约25-28x，META约22x，AMZN约32x（AWS利润撑起估值）。",
        "        PEG普遍在1.0-1.5之间，处于合理偏贵区间。",
        "【结论】整体合理，META相对最便宜（广告+AI双轮），AMZN AWS增速回升值得关注。",
    ]),
    ("存储HBM", [
        "【供需】需求：HBM需求爆炸，每块H100/H200 GPU配80GB HBM，算力订单=存储订单。",
        "        需求2：DRAM价格上涨周期，PC/手机库存去化完成，企业级SSD需求强。",
        "        供给：HBM产能极度紧张，SK海力士+MU合计占90%+，三星良率仍偏低。",
        "        供给2：HBM占用大量晶圆产能，挤压普通DRAM，普通DRAM价格同步上涨。",
        "【估值】MU Forward PE约10-12x，远低于半导体平均。市场担心周期顶部。",
        "        WDC PE约12x，STX约14x。存储股历史上在周期高点PE最低（利润见顶预期）。",
        "【结论】最大的低洼争议：如果HBM是新的结构性需求（而非纯周期），当前PE严重低估。",
        "        关键观察：云厂商capex是否持续增长 = HBM需求是否结构性。目前答案是肯定的。",
    ]),
    ("半导体设备", [
        "【供需】需求：全球建厂潮（美国CHIPS法案、日本、欧洲、中国）= 设备订单多年积压。",
        "        中国需求：虽有出口管制，中国本土扩产需求仍大，国内设备替代不足。",
        "        供给：ASML（EUV垄断）/ AMAT / LRCX / KLAC 全球寡头，6-18个月交期。",
        "【估值】AMAT Forward PE约18-20x，LRCX约18x，KLAC约22x。",
        "        PEG约0.8-1.2，处于合理到略低洼区间。",
        "【结论】低调的低洼。增长稳定，估值合理，受益于所有人建芯片厂，不依赖单一客户。",
    ]),
    ("CPO光模块", [
        "【供需】需求：800G/1.6T光模块是AI数据中心标配，CPO（共封装光学）是下一代。",
        "        算力密度每18个月翻倍 → 光互联带宽需求同步倍增 → 供不应求。",
        "        供给：技术壁垒高，全球只有少数几家能量产800G+（中际旭创、Coherent等）。",
        "【估值】COHR/LITE因整合期亏损，PE无意义。看PS和EV/Sales更合适。",
        "        A股中际旭创（300308）PE约30-40x，但增速100%+，PEG<1。",
        "        天孚通信（300394）PE约40-50x，毛利率50%+，定价权强。",
        "【结论】美股COHR因亏损估值混乱，A股中际旭创/天孚通信是更纯粹的标的。",
        "        当前A股CPO是被市场忽视的低洼（关注度不如AI芯片，但需求同样刚性）。",
    ]),
    ("机器人", [
        "【供需】需求：人口老龄化+人工成本上升，工厂自动化不可逆；Tesla Optimus引爆人形机器人预期。",
        "        供给：工业机器人（FANUC/ABB/安川）成熟市场，人形机器人技术仍早期。",
        "        ISRG（手术机器人）：医院装机量持续增长，耗材收入比硬件更稳定（高粘性）。",
        "【估值】ISRG Forward PE约55-65x，极贵，但增长持续30年，护城河最深。",
        "        TER约20-22x，合理。ABB约20x，合理。",
        "【结论】ISRG贵但质地极好（手术机器人垄断地位）。人形机器人A股标的多数0/5分，早期博弈。",
    ]),
]

for sector, lines in analyses:
    print()
    print(f"  ── {sector} ──")
    for line in lines:
        print(f"  {line}")

print()
print('=' * 108)
print('  低洼识别（当前最值得关注的机会）')
print('=' * 108)

lows = [
    ("🔵 第一低洼", "半导体设备（AMAT/LRCX/KLAC）",
     "PE 18-20x，PEG<1，全球建厂潮保证多年订单，估值被AI芯片光芒掩盖。最被低估的赛道。"),
    ("🔵 第二低洼", "存储/HBM（MU）",
     "Forward PE 10-12x，市场当它是周期股定价。若HBM是结构性需求（目前证据支持），则严重低估。"),
    ("🔵 第三低洼", "A股CPO（中际旭创/天孚通信）",
     "国内市场关注度远低于A股AI炒作主线，但800G光模块需求刚性，A股里最有定价权的AI算力受益标的。"),
    ("🟡 合理区间", "AMD",
     "相对NVDA有折价，AI GPU份额在增长，但增长验证不如NVDA充分，需持续观察。"),
    ("🟡 合理区间", "云计算（META/GOOGL）",
     "PE 22-28x，AI服务毛利率持续提升，META广告+AI双飞轮最便宜。"),
    ("🔴 充分定价", "NVIDIA",
     "PEG<1仍合理，但预期已极充分，任何业绩miss都会大幅回调，高位追入安全边际低。"),
    ("🔴 估值过高", "ISRG",
     "PE 60x+，质地极好但价格贵，适合长持不适合现在重仓买入。"),
]

for tag, name, desc in lows:
    print(f"\n  {tag}  {name}")
    print(f"  {desc}")

print()
print('=' * 108)
