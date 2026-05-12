#!/usr/bin/env python3
"""把股票分析结果同步到 Notion 数据库"""
import os
import sys
sys.path.insert(0, 'D:/project')
import requests
from datetime import datetime
from stocks_config import NOTION_TOKEN, NOTION_DATABASE_ID, STOCKS

HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Notion-Version": "2022-06-28",
    "Content-Type": "application/json",
}


def find_existing_page(code: str):
    """在数据库中查找已有的股票记录"""
    r = requests.post(
        f"https://api.notion.com/v1/databases/{NOTION_DATABASE_ID}/query",
        headers=HEADERS,
        json={"filter": {"property": "Code", "rich_text": {"equals": code}}}
    )
    results = r.json().get("results", [])
    return results[0]["id"] if results else None


def safe_num(val, divisor=1):
    if val is None:
        return None
    try:
        return round(float(val) / divisor, 2)
    except (TypeError, ValueError):
        return None


def build_properties(name, code, m, val_dict, score):
    pe_str = val_dict.get('市盈率-动态') or val_dict.get('市盈率') or ''
    pb_str = val_dict.get('市净率') or ''
    try:
        pe = round(float(str(pe_str).replace(',', '')), 2)
    except (ValueError, TypeError):
        pe = None
    try:
        pb = round(float(str(pb_str).replace(',', '')), 2)
    except (ValueError, TypeError):
        pb = None

    props = {
        "Name":       {"title": [{"text": {"content": name}}]},
        "Code":       {"rich_text": [{"text": {"content": code}}]},
        "Period":     {"rich_text": [{"text": {"content": str(m.get("report_date", ""))}}]},
        "UpdateDate": {"date": {"start": datetime.now().strftime("%Y-%m-%d")}},
        "Score":      {"number": score},
    }

    num_map = {
        "Revenue_B":   safe_num(m.get("revenue"), 1e8),
        "NetProfit_B": safe_num(m.get("net_profit"), 1e8),
        "GrossMargin": safe_num(m.get("gross_margin")),
        "NetMargin":   safe_num(m.get("net_margin")),
        "ROE":         safe_num(m.get("roe")),
        "DebtRatio":   safe_num(m.get("debt_ratio")),
        "PE":          pe,
        "PB":          pb,
    }
    for key, val in num_map.items():
        if val is not None:
            props[key] = {"number": val}

    return props


def build_page_icon():
    return {"emoji": "📈"}


def sync_to_notion(name, code, m, val_dict, score):
    props = build_properties(name, code, m, val_dict, score)
    icon = build_page_icon()
    existing_id = find_existing_page(code)

    if existing_id:
        r = requests.patch(
            f"https://api.notion.com/v1/pages/{existing_id}",
            headers=HEADERS,
            json={"icon": icon, "properties": props}
        )
        if r.status_code == 200:
            print(f"  已更新：{name}（{code}）")
        else:
            print(f"  更新失败：{r.json().get('message')}")
    else:
        r = requests.post(
            "https://api.notion.com/v1/pages",
            headers=HEADERS,
            json={"parent": {"database_id": NOTION_DATABASE_ID}, "icon": icon, "properties": props}
        )
        if r.status_code == 200:
            print(f"  已新增：{name}（{code}）")
            print(f"  链接：{r.json().get('url')}")
        else:
            print(f"  新增失败：{r.json().get('message')}")


if __name__ == "__main__":
    os.environ['NO_PROXY'] = 'sina.com,sinajs.cn,eastmoney.com,10jqka.com.cn'

    sys.path.insert(0, 'D:/project')
    sys.path.insert(0, 'D:/project/scripts')
    from stock_analysis import get_financial_reports, calc_metrics, get_valuation, score_stock

    target = sys.argv[1] if len(sys.argv) > 1 else None
    stocks = {}
    if target:
        if target in STOCKS:
            stocks = {target: STOCKS[target]}
        elif target in STOCKS.values():
            stocks = {k: v for k, v in STOCKS.items() if v == target}
    else:
        stocks = STOCKS

    for name, code in stocks.items():
        print(f"\n正在同步 {name}（{code}）...")
        try:
            income, balance, cashflow = get_financial_reports(code)
            m = calc_metrics(income, balance, cashflow)
            val_dict = get_valuation(code)
            score, _ = score_stock(m, val_dict)
            sync_to_notion(name, code, m, val_dict, score)
        except Exception as e:
            print(f"  失败：{e}")

    print("\n同步完成！")
