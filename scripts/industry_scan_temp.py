import akshare as ak
import os
import json

os.environ['NO_PROXY'] = '*'

results = {}

# 行业资金流近5日完整数据
try:
    df = ak.stock_sector_fund_flow_rank(indicator='5日', sector_type='行业资金流')
    flow_col = '5日主力净流入-净额'
    pct_col = '5日主力净流入-净占比'
    chg_col = '5日涨跌幅'
    name_col = '名称'
    max_col = '5日主力净流入最大股'

    df[flow_col] = df[flow_col].astype(float)
    df['流入亿'] = (df[flow_col] / 1e8).round(2)

    top_in = df.nlargest(20, flow_col)[[name_col, chg_col, '流入亿', pct_col, max_col]]
    top_out = df.nsmallest(10, flow_col)[[name_col, chg_col, '流入亿', pct_col, max_col]]

    results['流入TOP20'] = top_in.to_dict('records')
    results['流出TOP10'] = top_out.to_dict('records')
    results['总行业数'] = len(df)
except Exception as e:
    results['错误'] = str(e)

# 北向资金
try:
    df_n = ak.stock_hsgt_hist_em(symbol='北上资金')
    results['北向资金近10日'] = df_n.tail(10).to_dict('records')
except Exception as e:
    try:
        df_n = ak.stock_em_hsgt_north_flow()
        results['北向资金'] = df_n.tail(10).to_dict('records')
    except Exception as e2:
        results['北向资金错误'] = f'{e} | {e2}'

with open('industry_scan_result.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2, default=str)

print("完成")
