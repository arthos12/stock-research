#!/usr/bin/env python3
"""各赛道估值快照：PE / Forward PE / PEG / 营收增速 / 毛利率"""
import sys, io, math, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import yfinance as yf

SECTORS = {
    "AI算力芯片": ["NVDA", "AMD", "INTC"],
    "云计算平台": ["MSFT", "AMZN", "GOOGL", "META"],
    "存储HBM":   ["MU", "WDC", "STX"],
    "半导体设备": ["AMAT", "LRCX", "KLAC"],
    "CPO光模块": ["COHR", "LITE"],
    "机器人":    ["ISRG", "TER", "ABB"],
}

def safe(v):
    if v is None: return None
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except: return None

def peg(pe, growth):
    if pe and growth and growth > 0:
        return pe / growth
    return None

rows = []
for sector, tickers in SECTORS.items():
    for tk in tickers:
        try:
            s = yf.Ticker(tk)
            info = s.info
            inc  = s.financials

            pe_trail  = safe(info.get('trailingPE'))
            pe_fwd    = safe(info.get('forwardPE'))
            rev_growth= safe(info.get('revenueGrowth'))   # TTM YoY %
            earn_growth=safe(info.get('earningsGrowth'))
            gm        = safe(info.get('grossMargins'))
            ps        = safe(info.get('priceToSalesTrailing12Months'))
            mktcap    = safe(info.get('marketCap'))
            ev_ebitda = safe(info.get('enterpriseToEbitda'))
            price     = safe(info.get('currentPrice') or info.get('regularMarketPrice'))
            debt_eq   = safe(info.get('debtToEquity'))

            # 近两年营收增速（从财报直接算）
            rev_yoy_calc = None
            if inc is not None and not inc.empty and len(inc.columns) >= 2:
                r0 = safe(inc.loc['Total Revenue', inc.columns[0]] if 'Total Revenue' in inc.index else None)
                r1 = safe(inc.loc['Total Revenue', inc.columns[1]] if 'Total Revenue' in inc.index else None)
                if r0 and r1 and r1 != 0:
                    rev_yoy_calc = (r0 - r1) / abs(r1) * 100

            peg_ratio = peg(pe_fwd, (rev_growth or 0) * 100)

            rows.append({
                'sector': sector, 'tk': tk,
                'price': price, 'mktcap_b': mktcap/1e9 if mktcap else None,
                'pe_trail': pe_trail, 'pe_fwd': pe_fwd,
                'peg': peg_ratio,
                'ev_ebitda': ev_ebitda,
                'ps': ps,
                'gm': gm*100 if gm else None,
                'rev_growth': (rev_growth or 0)*100 if rev_growth else rev_yoy_calc,
                'earn_growth': (earn_growth or 0)*100 if earn_growth else None,
                'debt_eq': debt_eq,
            })
        except Exception as e:
            rows.append({'sector': sector, 'tk': tk, 'error': str(e)})

print(json.dumps(rows, ensure_ascii=False, default=str))
