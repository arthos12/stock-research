"""_fetch_a.py 集成测试 — 需要新浪 API 可访问（国内网络/TUN 代理）"""
import json
import subprocess
import sys
import os

SCRIPT = "D:/project/scripts/_fetch_a.py"

def run_fetcher(tickers):
    result = subprocess.run(
        [sys.executable, SCRIPT, ",".join(tickers)],
        stdout=subprocess.PIPE,
        stderr=None,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    assert result.returncode == 0, f"fetcher 非 0 退出"
    return json.loads(result.stdout)

def test_fetch_zhongjixuchuang():
    """中际旭创 300308 应有财报数据"""
    data = run_fetcher(["300308"])
    assert len(data) == 1
    s = data[0]
    assert s["ticker"] == "300308"
    assert s["market"] == "A"
    assert s["fetch_error"] is None
    assert s["price"] is not None and s["price"] > 0
    assert s["rev_growth_yoy"] is not None, "应有营收增速"
    assert s["gross_margin"] is not None, "应有毛利率"
    assert isinstance(s["rev_history"], list) and len(s["rev_history"]) >= 2
    # A股无分析师数据
    assert s["analyst_target_mean"] is None
    assert s["peg"] is None or isinstance(s["peg"], float)
    print(f"PASS test_fetch_zhongjixuchuang  price={s['price']} rev_g={s['rev_growth_yoy']:.1%} gm={s['gross_margin']:.1%}")

def test_fetch_multiple_a():
    """批量 A 股"""
    data = run_fetcher(["300308", "300394"])
    assert len(data) == 2
    tickers = {s["ticker"] for s in data}
    assert "300308" in tickers and "300394" in tickers
    print(f"PASS test_fetch_multiple_a  tickers={tickers}")

def test_json_structure_a():
    """A 股 JSON 结构与美股相同（部分字段为 null）"""
    data = run_fetcher(["300308"])
    s = data[0]
    required_fields = [
        "ticker", "name", "market", "price", "rev_growth_yoy", "profit_growth_yoy",
        "rev_history", "gross_margin", "pe_trailing",
        "from_52w_high_pct", "capex_history", "capex_trend",
        "analyst_target_mean", "profit_quality", "data_quality", "warnings", "fetch_error",
    ]
    for field in required_fields:
        assert field in s, f"缺少字段: {field}"
    print(f"PASS test_json_structure_a  quality={s['data_quality']}")

if __name__ == "__main__":
    test_fetch_zhongjixuchuang()
    test_fetch_multiple_a()
    test_json_structure_a()
    print("\n_fetch_a.py 集成测试全部通过")
