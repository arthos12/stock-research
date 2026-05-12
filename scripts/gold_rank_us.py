#!/usr/bin/env python3
"""美股贵金属个股评分（仅 yfinance）"""
import sys, io, math, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import yfinance as yf
import pandas as pd

YEARS_BACK = 4

def safe(v):
    if v is None: return None
    try:
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    except: return None

def avg(lst):
    c = [v for v in lst if v is not None]
    return sum(c)/len(c) if c else None

def yoy(series):
    r = []
    for i in range(1, len(series)):
        p, c = series[i-1], series[i]
        if p and c and p != 0: r.append((c-p)/abs(p)*100)
        else: r.append(None)
    return r

def trend(vals):
    c = [v for v in vals if v is not None]
    if len(c) < 2: return 'N/A'
    ups = sum(1 for i in range(1,len(c)) if c[i] > c[i-1])
    n = len(c)-1
    if ups >= n-1 and ups > 0: return 'up'
    if ups <= 1 and n >= 2: return 'down'
    return 'mixed'

US_STOCKS = [
    ('NEM',  'Newmont Corp',           'Miner',     '全球最大，产量600万盎司/年'),
    ('AEM',  'Agnico Eagle',           'Miner',     '高品位低成本，加拿大为主'),
    ('KGC',  'Kinross Gold',           'Miner',     '中型矿商，多国布局，PE低'),
    ('AU',   'AngloGold Ashanti',      'Miner',     '南非起家，非洲+美洲'),
    ('PAAS', 'Pan American Silver',    'Miner',     '白银为主，金银兼采'),
    ('WPM',  'Wheaton Precious Metals','Streaming', '黄金+白银流媒，锁定低价采购'),
    ('FNV',  'Franco-Nevada',          'Royalty',   '纯版税，毛利率90%，零运营风险'),
]

results = []
for tk, name, biz, note in US_STOCKS:
    try:
        s    = yf.Ticker(tk)
        info = s.info
        inc  = s.financials
        cf   = s.cashflow

        cutoff = pd.Timestamp.now().year - YEARS_BACK
        revs, nis, gms, cxs = [], [], [], []

        if inc is not None and not inc.empty:
            for col in sorted(inc.columns, key=lambda c: c.year):
                if col.year < cutoff: continue
                r = safe(inc.loc['Total Revenue', col] if 'Total Revenue' in inc.index else None)
                g = safe(inc.loc['Gross Profit',  col] if 'Gross Profit'  in inc.index else None)
                n = safe(inc.loc['Net Income',    col] if 'Net Income'    in inc.index else None)
                revs.append(r/1e9 if r else None)
                gms.append(g/r*100 if g and r else None)
                nis.append(n/1e9 if n else None)

        if cf is not None and not cf.empty:
            for col in sorted(cf.columns, key=lambda c: c.year):
                if col.year < cutoff: continue
                for f in ['Capital Expenditure', 'Purchase Of Plant And Equipment']:
                    if f in cf.index:
                        v = safe(cf.loc[f, col])
                        cxs.append(abs(v)/1e9 if v else None)
                        break

        rev_yoys = yoy(revs)
        ni_yoys  = yoy(nis)
        rev_avg  = avg(rev_yoys)
        ni_avg   = avg(ni_yoys)
        clean_gm = [v for v in gms if v is not None]
        gm_change= (clean_gm[-1]-clean_gm[0]) if len(clean_gm)>=2 else None
        gm_trend = trend(gms)
        cx_trend = trend(cxs)

        price  = safe(info.get('currentPrice') or info.get('regularMarketPrice'))
        mktcap = safe(info.get('marketCap'))
        pe     = safe(info.get('trailingPE') or info.get('forwardPE'))

        score = 0
        rev_sc = 1 if (rev_avg and rev_avg >= 10) else 0;                              score += rev_sc
        ni_sc  = 1 if (ni_avg and ni_avg > 0 and trend(ni_yoys)=='up') else 0;         score += ni_sc
        gm_sc  = 1 if (gm_trend in ('up','mixed') and gm_change and gm_change >= 0) else 0; score += gm_sc
        cx_sc  = 1 if cx_trend == 'up' else 0;                                         score += cx_sc
        ql_sc  = 1 if (ni_avg and rev_avg and ni_avg > rev_avg) else 0;                score += ql_sc

        results.append({
            'tk': tk, 'name': name, 'biz': biz, 'note': note,
            'score': score,
            'rev_avg': rev_avg, 'ni_avg': ni_avg,
            'latest_gm': clean_gm[-1] if clean_gm else None,
            'gm_change': gm_change,
            'latest_rev': revs[-1] if revs else None,
            'latest_ni':  nis[-1]  if nis  else None,
            'price': price, 'mktcap': mktcap, 'pe': pe,
            'scores': {'营收增速':rev_sc,'利润增速':ni_sc,'毛利率':gm_sc,'资本开支':cx_sc,'利润质量':ql_sc},
        })
    except Exception as e:
        pass

# output JSON for combining
print(json.dumps(results, ensure_ascii=False))
