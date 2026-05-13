# 股票配置文件 — 示例模板（复制为 stocks_config.py 使用）
# 真实 stocks_config.py 在 .gitignore 中，不上传 GitHub
import os

STOCKS = {
    "中国巨石": "600176",
    "罗博特科": "300757",
}

# Notion 配置（通过环境变量设置，不要在代码中硬编码）
NOTION_TOKEN = os.environ.get("NOTION_TOKEN", "")
NOTION_DATABASE_ID = os.environ.get("NOTION_DATABASE_ID", "")

SCORE_WEIGHTS = {
    "peg":            {"max": 3.0, "thresholds": [0.8, 1.5, 2.5]},
    "rev_growth":     {"max": 2.0, "thresholds": [0.50, 0.20, 0.05]},
    "gross_margin":   {"max": 2.0, "thresholds": [0.40, 0.20, 0.15]},
    "profit_quality": {"max": 1.0},
    "price_position": {"max": 1.0, "thresholds": [-0.40, -0.20, -0.05]},
    "capex_bonus":    0.5,
    "insider_bonus":  0.5,
}

PRESETS = {
    "半导体设备": ["ASML", "AMAT", "LRCX", "KLAC", "ONTO", "688012", "002371", "688120", "688082", "688037", "688072", "300604"],
    "液冷散热":   ["VRT", "ETN", "GNRC", "002837", "301018", "300990", "600481", "000333"],
    "云平台":     ["MSFT", "AMZN", "GOOGL", "META"],
    "AI芯片":    ["NVDA", "AMD", "AVGO", "MRVL"],
    "CPO光模块": ["COHR", "LITE", "FN", "AAOI", "300308", "300394"],
    "存储HBM":   ["MU", "WDC", "STX"],
}

SECTOR_MAP = {
    "ASML": "半导体设备", "AMAT": "半导体设备", "LRCX": "半导体设备", "KLAC": "半导体设备", "ONTO": "半导体设备",
    "688012": "半导体设备", "002371": "半导体设备", "688120": "半导体设备", "688082": "半导体设备",
    "688037": "半导体设备", "688072": "半导体设备", "300604": "半导体设备",
    "VRT": "液冷散热", "ETN": "液冷散热", "GNRC": "液冷散热",
    "002837": "液冷散热", "301018": "液冷散热", "300990": "液冷散热", "600481": "液冷散热", "000333": "液冷散热",
    "MSFT": "云平台", "AMZN": "云平台", "GOOGL": "云平台", "META": "云平台",
    "NVDA": "AI芯片", "AMD": "AI芯片", "AVGO": "AI芯片", "MRVL": "AI芯片",
    "COHR": "CPO光模块", "LITE": "CPO光模块", "FN": "CPO光模块", "AAOI": "CPO光模块",
    "300308": "CPO光模块", "300394": "CPO光模块",
    "MU": "存储HBM", "WDC": "存储HBM", "STX": "存储HBM",
    "SMCI": "AI算力", "CRDO": "AI算力",
    "301358": "电池材料", "688416": "存储芯片", "301666": "企业SSD",
    "301536": "半导体", "688223": "半导体",
}
