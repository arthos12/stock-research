import akshare as ak
import os, json
os.environ['NO_PROXY'] = '*'

results = {}

# 测试1：行业成分股
try:
    df = ak.stock_board_industry_cons_em(symbol='玻璃玻纤')
    results['成分股列名'] = df.columns.tolist()
    results['成分股行数'] = len(df)
    results['成分股样本'] = df[['代码','名称','最新价','总市值']].head(5).to_dict('records')
    print(f"成分股：{len(df)}家，列：{df.columns.tolist()}")
except Exception as e:
    results['成分股错误'] = str(e)
    print(f"成分股失败：{e}")

# 测试2：单股财务摘要（看有哪些字段）
try:
    # 中国巨石 600176
    df2 = ak.stock_financial_abstract_ths(symbol='600176', indicator='按年度')
    results['财务摘要列名'] = df2.columns.tolist()
    results['财务摘要行数'] = len(df2)
    results['财务摘要样本'] = df2.head(4).to_dict('records')
    print(f"财务摘要列：{df2.columns.tolist()}")
    print(df2.head(4).to_string())
except Exception as e:
    results['财务摘要错误'] = str(e)
    print(f"财务摘要失败：{e}")

# 测试3：资产负债表（查合同负债）
try:
    df3 = ak.stock_balance_sheet_by_yearly_em(symbol='600176')
    cols = df3.columns.tolist()
    results['资产负债表列名'] = cols[:30]
    # 找合同负债相关列
    order_cols = [c for c in cols if any(k in str(c) for k in ['合同', '预收', '负债', '订单'])]
    results['订单相关列'] = order_cols
    print(f"资产负债表列数：{len(cols)}")
    print(f"订单相关列：{order_cols}")
except Exception as e:
    results['资产负债表错误'] = str(e)
    print(f"资产负债表失败：{e}")

# 测试4：现金流量表（查资本开支）
try:
    df4 = ak.stock_cash_flow_sheet_by_yearly_em(symbol='600176')
    cols4 = df4.columns.tolist()
    capex_cols = [c for c in cols4 if any(k in str(c) for k in ['资本', '购建', '固定资产', '支付'])]
    results['资本开支相关列'] = capex_cols[:10]
    print(f"现金流列：{capex_cols[:10]}")
except Exception as e:
    results['现金流错误'] = str(e)
    print(f"现金流失败：{e}")

with open('test_apis_result.json', 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=2, default=str)
print("\n结果写入 test_apis_result.json")
