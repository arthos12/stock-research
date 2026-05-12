#!/usr/bin/env python3
"""
AI基建 + 新能源 核心产业成分股
数据来源：东方财富行业板（BK代码直连，跳过名称查询）
"""
import sys, io, json, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import pandas as pd
import requests

_EM_HOST = "http://push2delay.eastmoney.com"
_EM_UT   = "bd1d9ddb04089700cf9c27f6f7426281"

# ── 10 大核心产业（BK代码已确认） ──
INDUSTRIES = [
    # AI 基建 ──────────────────────────────────────────────
    {"name": "半导体",         "bk": "BK1036", "theme": "AI基建",
     "note": "AI芯片+国产替代核心，中芯国际、北方华创等"},
    {"name": "光模块/CPO",     "bk": "手动精选", "theme": "AI基建",
     "note": "光模块/CPO核心标的（手动核对），中际旭创、天孚通信、新易盛、华工科技等16家"},
    {"name": "数字芯片设计",   "bk": "BK1331", "theme": "AI基建",
     "note": "GPU/NPU/FPGA国产替代，寒武纪等"},
    {"name": "集成电路封测",   "bk": "BK1328", "theme": "AI基建",
     "note": "CoWoS先进封装瓶颈，长电科技、通富微电等"},
    {"name": "模拟芯片设计",   "bk": "BK1330", "theme": "AI基建",
     "note": "TI/ADI国产替代，圣邦股份、思瑞浦等"},
    {"name": "机器人",         "bk": "BK1408", "theme": "AI基建",
     "note": "人形+工业机器人，拓普集团、绿的谐波等"},
    # 新能源 ──────────────────────────────────────────────
    {"name": "电池",           "bk": "BK1033", "theme": "新能源",
     "note": "动力+储能电池，宁德时代、亿纬锂能等"},
    {"name": "光伏设备",       "bk": "BK1031", "theme": "新能源",
     "note": "光伏整机+设备，隆基绿能、晶澳等"},
    {"name": "风电设备",       "bk": "BK1032", "theme": "新能源",
     "note": "风机+零部件，金风科技、明阳智能等"},
    {"name": "电力设备",       "bk": "BK1200", "theme": "新能源",
     "note": "特高压+新型电力系统，国电南瑞、许继电气等"},
]


def get_board_stocks(bk_code, top_n=999):
    """用 BK 代码直接拉成分股，按市净率从低到高排"""
    params = {
        "pn": "1", "pz": "200", "po": "1", "np": "1",
        "ut": _EM_UT, "fltt": "2", "invt": "2", "fid": "f3",
        "fs": f"b:{bk_code} f:!50",
        "fields": "f12,f14,f2,f3,f9,f23",
    }
    r = requests.get(f"{_EM_HOST}/api/qt/clist/get", params=params, timeout=15)
    data = r.json().get("data", {}).get("diff", [])
    rows = [{"代码": d["f12"], "名称": d["f14"],
             "最新价": d.get("f2"), "涨跌幅": d.get("f3"),
             "市盈率(动态)": d.get("f9"), "市净率": d.get("f23")} for d in data]
    df = pd.DataFrame(rows)
    for c in ["最新价", "涨跌幅", "市盈率(动态)", "市净率"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df_valid = df[df["市净率"] > 0].sort_values("市净率")
    df_neg   = df[df["市净率"] <= 0]
    df_na    = df[df["市净率"].isna()]
    return pd.concat([df_valid, df_neg, df_na]).head(top_n).reset_index(drop=True)


if __name__ == '__main__':
    print()
    print('=' * 70)
    print('  AI基建 + 新能源 核心产业成分股')
    print('=' * 70)

    result = {}
    for ind in INDUSTRIES:
        print(f"\n[{ind['theme']}] 正在拉取：{ind['name']} ({ind['bk']})...")
        try:
            df = get_board_stocks(ind["bk"])
            if df.empty:
                print("  无数据")
                continue
            result[ind["name"]] = {
                "bk": ind["bk"], "theme": ind["theme"],
                "note": ind["note"], "count": len(df),
                "stocks": df.to_dict("records"),
            }
            print(f"  共 {len(df)} 家  |  {ind['note']}")
            for _, row in df.head(8).iterrows():
                pb = f"PB:{row['市净率']:.1f}" if pd.notna(row.get("市净率")) else ""
                pe = f"PE:{row['市盈率(动态)']:.0f}" if pd.notna(row.get("市盈率(动态)")) and row.get("市盈率(动态)") > 0 else ""
                print(f"    {row['代码']}  {row['名称']:<12} {pb}  {pe}")
            if len(df) > 8:
                print(f"    ... 还有 {len(df)-8} 家")
        except Exception as e:
            print(f"  [ERROR] {e}")
        time.sleep(0.5)

    with open("D:/project/data/industry_stocks_full.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2, default=str)

    total = sum(v["count"] for v in result.values())
    print(f"\n完整数据已保存 → D:/project/data/industry_stocks_full.json")
    print(f"共 {len(result)} 个产业，{total} 家公司")
