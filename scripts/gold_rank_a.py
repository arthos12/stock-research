#!/usr/bin/env python3
"""A股贵金属个股评分（仅 akshare）"""
import sys, io, math, time, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
import os; os.environ['NO_PROXY'] = '*'
import akshare as ak
import pandas as pd

YEARS_BACK = 4

def parse_val(val):
    if val is None or str(val).strip() in ('','False','--','nan'): return None
    s = str(val).strip()
    if s.endswith('%'):
        try: return float(s[:-1])
        except: return None
    mul = 1.0
    if '亿' in s: s = s.replace('亿','')
    elif '万' in s: mul = 0.0001; s = s.replace('万','')
    try: return float(s)*mul
    except: return None

def avg(lst):
    c = [v for v in lst if v is not None]
    return sum(c)/len(c) if c else None

def trend(vals):
    c = [v for v in vals if v is not None]
    if len(c) < 2: return 'N/A'
    ups = sum(1 for i in range(1,len(c)) if c[i] > c[i-1])
    n = len(c)-1
    if ups >= n-1 and ups > 0: return 'up'
    if ups <= 1 and n >= 2: return 'down'
    return 'mixed'

A_STOCKS = [
    ('601899', '紫金矿业', '铜+金+银综合矿商，弹性最大，规模最大'),
    ('600547', '山东黄金', '国内最大纯黄金矿商，储量丰富'),
    ('600988', '赤峰黄金', '内蒙+非洲矿权，高弹性'),
    ('600489', '中金黄金', '央企，国内产量稳定，低风险'),
    ('000975', '山金国际', '中型矿商，成长性较好'),
    ('601069', '西部黄金', '新疆矿山，储量大'),
    ('002155', '湖南黄金', '湖南地区，金银兼产'),
]

results = []
for code, name, note in A_STOCKS:
    try:
        df = ak.stock_financial_abstract_ths(symbol=code, indicator='按年度')
        time.sleep(0.6)
        cutoff = pd.Timestamp.now().year - YEARS_BACK
        revs, rev_yoys, np_yoys, gms = [], [], [], []

        for _, row in df.iterrows():
            y = row.get('报告期')
            if not y or int(y) < cutoff: continue
            revs.append(parse_val(row.get('营业总收入')))
            rev_yoys.append(parse_val(row.get('营业总收入同比增长率')))
            np_yoys.append(parse_val(row.get('净利润同比增长率')))
            gms.append(parse_val(row.get('销售毛利率')))

        if not revs: continue

        rev_avg  = avg(rev_yoys)
        ni_avg   = avg(np_yoys)
        clean_gm = [v for v in gms if v is not None]
        gm_change= (clean_gm[-1]-clean_gm[0]) if len(clean_gm)>=2 else None
        gm_trend = trend(gms)

        cl_vals, cx_vals = [], []
        try:
            prefix = f"sh{code}" if code.startswith('6') else f"sz{code}"
            bal = ak.stock_financial_report_sina(stock=prefix, symbol='资产负债表')
            time.sleep(0.6)
            dc = '报告日' if '报告日' in bal.columns else bal.columns[0]
            for _, row in bal[bal[dc].astype(str).str.endswith('1231')].iterrows():
                ys = str(row.get(dc,''))[:4]
                if not ys.isdigit() or int(ys) < cutoff: continue
                total = None
                for f in ['合同负债','合同负债(元)','预收款项','预收账款']:
                    raw = row.get(f)
                    if raw is not None and str(raw).strip() not in ('','nan','--'):
                        try: total = (total or 0) + float(str(raw).replace(',',''))/1e8
                        except: pass
                if total is not None: cl_vals.append(total)
        except: pass

        try:
            prefix = f"sh{code}" if code.startswith('6') else f"sz{code}"
            cf = ak.stock_financial_report_sina(stock=prefix, symbol='现金流量表')
            time.sleep(0.6)
            dc = '报告日' if '报告日' in cf.columns else cf.columns[0]
            for _, row in cf[cf[dc].astype(str).str.endswith('1231')].iterrows():
                ys = str(row.get(dc,''))[:4]
                if not ys.isdigit() or int(ys) < cutoff: continue
                for col in row.index:
                    if '购建固定资产' in str(col):
                        raw = row.get(col)
                        if raw is not None and str(raw).strip() not in ('','nan','--'):
                            try: cx_vals.append(float(str(raw).replace(',',''))/1e8)
                            except: pass
                        break
        except: pass

        score = 0
        rev_sc = 1 if (rev_avg and rev_avg >= 10) else 0;                               score += rev_sc
        ni_sc  = 1 if (ni_avg and ni_avg > 0 and trend(np_yoys)=='up') else 0;          score += ni_sc
        gm_sc  = 1 if (gm_trend in ('up','mixed') and gm_change and gm_change >= 0) else 0; score += gm_sc
        cl_sc  = 1 if trend(cl_vals) == 'up' else 0;                                    score += cl_sc
        cx_sc  = 1 if trend(cx_vals) == 'up' else 0;                                    score += cx_sc

        # 额外财务指标（用于展示）
        try:
            info_df = ak.stock_individual_info_em(symbol=code)
            pe  = None; pb = None
            for _, r2 in info_df.iterrows():
                if '市盈率' in str(r2.iloc[0]): pe = parse_val(r2.iloc[1])
                if '市净率' in str(r2.iloc[0]): pb = parse_val(r2.iloc[1])
        except:
            pe = pb = None

        results.append({
            'code': code, 'name': name, 'note': note,
            'score': score,
            'rev_avg': rev_avg, 'ni_avg': ni_avg,
            'latest_gm': clean_gm[-1] if clean_gm else None,
            'gm_change': gm_change,
            'latest_rev': revs[-1] if revs else None,
            'pe': pe, 'pb': pb,
            'scores': {'营收增速':rev_sc,'利润增速':ni_sc,'毛利率':gm_sc,'合同负债':cl_sc,'资本开支':cx_sc},
        })
    except Exception as e:
        pass

print(json.dumps(results, ensure_ascii=False))
