#!/usr/bin/env python3
import sys, io, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import yfinance as yf

US_TICKERS = {
    'NEM':  ('Newmont Corp',           'Miner',     '最大黄金矿商，全球分布'),
    'GOLD': ('Barrick Gold',           'Miner',     '第二大，低成本矿山'),
    'AEM':  ('Agnico Eagle',           'Miner',     '加拿大，高品位矿'),
    'KGC':  ('Kinross Gold',           'Miner',     '中型，多国布局'),
    'AU':   ('AngloGold Ashanti',      'Miner',     '南非，成本改善中'),
    'WPM':  ('Wheaton Precious Metals','Streaming', '黄金+白银流媒体，固定采购成本'),
    'FNV':  ('Franco-Nevada',          'Royalty',   '纯版税模式，零采矿风险'),
    'PAAS': ('Pan American Silver',    'Miner',     '最大白银矿商之一'),
}

def safe(v):
    if v is None: return None
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except: return None

print()
print('=' * 90)
print('  美股贵金属板块  个股分析  2026-05-08')
print('=' * 90)
print(f"  {'代码':<5} {'公司':<22} {'类型':<10} {'股价USD':>8} {'市值B':>7} {'PE':>7} {'毛利率':>7} {'营收YoY':>9} {'净利YoY':>9}")
print('  ' + '-' * 86)

results = []
for tk, (name, biz, note) in US_TICKERS.items():
    try:
        s = yf.Ticker(tk)
        info = s.info
        price  = safe(info.get('currentPrice') or info.get('regularMarketPrice'))
        mktcap = safe(info.get('marketCap'))
        pe     = safe(info.get('trailingPE') or info.get('forwardPE'))
        gm     = safe(info.get('grossMargins'))

        inc = s.financials
        rev_yoy = ni_yoy = None
        rev_b = ni_b = None
        if inc is not None and not inc.empty and len(inc.columns) >= 2:
            r0 = safe(inc.loc['Total Revenue', inc.columns[0]] if 'Total Revenue' in inc.index else None)
            r1 = safe(inc.loc['Total Revenue', inc.columns[1]] if 'Total Revenue' in inc.index else None)
            n0 = safe(inc.loc['Net Income', inc.columns[0]] if 'Net Income' in inc.index else None)
            n1 = safe(inc.loc['Net Income', inc.columns[1]] if 'Net Income' in inc.index else None)
            if r0: rev_b = r0 / 1e9
            if n0: ni_b  = n0 / 1e9
            if r0 and r1 and r1 != 0: rev_yoy = (r0 - r1) / abs(r1) * 100
            if n0 and n1 and n1 != 0: ni_yoy  = (n0 - n1) / abs(n1) * 100

        price_s  = f"${price:.2f}"  if price  else 'N/A'
        cap_s    = f"${mktcap/1e9:.1f}B" if mktcap else 'N/A'
        pe_s     = f"{pe:.1f}x"    if pe     else 'N/A'
        gm_s     = f"{gm*100:.1f}%" if gm     else 'N/A'
        rev_s    = (f"+{rev_yoy:.1f}%" if rev_yoy > 0 else f"{rev_yoy:.1f}%") if rev_yoy else 'N/A'
        ni_s     = (f"+{ni_yoy:.1f}%"  if ni_yoy  > 0 else f"{ni_yoy:.1f}%")  if ni_yoy  else 'N/A'

        print(f"  {tk:<5} {name:<22} {biz:<10} {price_s:>8} {cap_s:>7} {pe_s:>7} {gm_s:>7} {rev_s:>9} {ni_s:>9}")
        results.append((tk, name, biz, note, price, mktcap, pe, gm, rev_b, ni_b, rev_yoy, ni_yoy))
    except Exception as e:
        print(f"  {tk:<5} {name:<22} 获取失败: {e}")

print()
print('  业务模式说明')
print('  ' + '-' * 86)
print('  Miner    （矿商）：自己挖矿，成本固定，金价每上涨1%，利润弹性约3-5%（杠杆效应）')
print('  Streaming（流媒体）：预付资金给矿商，以固定低价买入产量，永不稀释，金价上涨纯收益')
print('  Royalty  （版税）：收取矿山销售额的一定比例，零采矿风险，毛利率最高（FNV达90%+）')
print()

print('  各公司核心特征')
print('  ' + '-' * 86)
for tk, (name, biz, note) in US_TICKERS.items():
    print(f"  {tk:<5}  {note}")

print()
print('  贵金属价格驱动因素（为什么在创新高）')
print('  ' + '-' * 86)
print('  1. 全球央行购金（中国/印度/俄罗斯/波兰持续增持，去美元化）')
print('  2. 美联储降息预期（实际利率下降 → 黄金持有成本降低）')
print('  3. 地缘政治避险（中东/乌克兰/台海风险溢价）')
print('  4. 美元走弱趋势（关税战 → 美元信用折扣）')
print('  5. ETF资金回流（GLD/SLV重新大量买入）')
print()
print('  利润杠杆效应（矿商为何涨幅远超金价）')
print('  ' + '-' * 86)
print('  金价从2023年底1900→2026年3100+美元/盎司，涨幅约63%')
print('  矿商AISC（全维持成本）约1200-1600美元/盎司，固定成本不变')
print('  金价每涨100美元 → 利润增量 = 产量 × 100美元')
print('  → 利润弹性是金价弹性的3-5倍，股票涨幅远超金价')
print('=' * 90)

# A股部分
print()
print('=' * 90)
print('  A股贵金属主要标的')
print('=' * 90)
print(f"  {'代码':<8} {'名称':<10} {'特点'}")
print('  ' + '-' * 60)
a_stocks = [
    ('600547', '山东黄金', '国内最大黄金矿商，储量丰富，成本偏高'),
    ('600489', '中金黄金', '央企，海外矿权少，国内产量稳定'),
    ('000975', '山金国际', '中型矿商，成长性较好'),
    ('600988', '赤峰黄金', '内蒙+非洲矿权，弹性大'),
    ('601069', '西部黄金', '新疆矿山，储量大'),
    ('002155', '湖南黄金', '湖南地区，金银兼产'),
    ('601899', '紫金矿业', '铜金银综合矿商，弹性最大，规模最大'),
]
for code, name, note in a_stocks:
    print(f"  {code:<8} {name:<10} {note}")

print()
print('  A股 vs 美股贵金属比较')
print('  ' + '-' * 60)
print('  成本：A股矿商AISC普遍高于海外（人工+合规成本高）')
print('  弹性：紫金矿业（601899）弹性最大（铜金双主线）')
print('  估值：A股普遍比美股贵（流通溢价），但受益金价逻辑相同')
print('  首选：美股 WPM/FNV（零采矿风险，纯金价弹性）；A股 紫金矿业')
print('=' * 90)
