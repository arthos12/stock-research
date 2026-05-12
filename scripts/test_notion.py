import sys
sys.path.insert(0, 'D:/project')
import requests
from stocks_config import NOTION_TOKEN, NOTION_DATABASE_ID

headers = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Notion-Version": "2022-06-28",
    "Content-Type": "application/json",
}

# 1. 先看数据库现有字段
r = requests.get(
    f"https://api.notion.com/v1/databases/{NOTION_DATABASE_ID}",
    headers=headers
)
db = r.json()
print("状态:", r.status_code)
props = db.get("properties", {})
print("现有字段:", list(props.keys()))

# 2. 添加字段
payload = {
    "properties": {
        "Code":        {"rich_text": {}},
        "Period":      {"rich_text": {}},
        "Revenue_B":   {"number": {"format": "number"}},
        "NetProfit_B": {"number": {"format": "number"}},
        "GrossMargin": {"number": {"format": "number"}},
        "NetMargin":   {"number": {"format": "number"}},
        "ROE":         {"number": {"format": "number"}},
        "DebtRatio":   {"number": {"format": "number"}},
        "PE":          {"number": {"format": "number"}},
        "PB":          {"number": {"format": "number"}},
        "Score":       {"number": {"format": "number"}},
        "UpdateDate":  {"date": {}},
    }
}
r2 = requests.patch(
    f"https://api.notion.com/v1/databases/{NOTION_DATABASE_ID}",
    headers=headers,
    json=payload
)
print("\n添加字段状态:", r2.status_code)
if r2.status_code == 200:
    new_props = r2.json().get("properties", {})
    print("更新后字段:", list(new_props.keys()))
else:
    print("错误:", r2.json().get("message"))
