"""_fetch_us.py 集成测试 — 需要真实网络（VPN）"""
import json
import subprocess
import sys
import os

SCRIPT = os.path.join("D:/project/scripts/_fetch_us.py")

def run_fetcher(tickers):
    result = subprocess.run(
        [sys.executable, SCRIPT, ",".join(tickers)],
        stdout=subprocess.PIPE,
        stderr=None,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    assert result.returncode == 0, f"fetcher 非 0 退出: {result.returncode}"
    return json.loads(result.stdout)

def test_fetch_meta():
    """META 应该返回完整数据"""
    data = run_fetcher(["META"])
    assert len(data) == 1
    s = data[0]
    assert s["ticker"] == "META"
    assert s["market"] == "US"
    assert s["fetch_error"] is None
    assert isinstance(s["price"], float) and s["price"] > 0
    assert isinstance(s["peg"], (float, type(None)))
    assert isinstance(s["gross_margin"], float)
    assert isinstance(s["rev_history"], list) and len(s["rev_history"]) >= 2
    assert s["from_52w_high_pct"] is not None
    print(f"PASS test_fetch_meta  price=${s['price']:.2f} peg={s['peg']} gm={s['gross_margin']:.1%}")

def test_fetch_multiple():
    """批量拉取 META + NVDA，两条都有数据"""
    data = run_fetcher(["META", "NVDA"])
    assert len(data) == 2
    tickers = {s["ticker"] for s in data}
    assert "META" in tickers and "NVDA" in tickers
    print(f"PASS test_fetch_multiple  tickers={tickers}")

def test_invalid_ticker_no_crash():
    """无效 ticker 不崩溃，返回 fetch_error 字段"""
    data = run_fetcher(["INVALID_XXXX_999"])
    assert len(data) == 1
    assert data[0]["fetch_error"] is not None
    print(f"PASS test_invalid_ticker_no_crash  error={data[0]['fetch_error']}")

def test_json_structure_complete():
    """验证 JSON 结构包含所有规格字段"""
    data = run_fetcher(["MSFT"])
    s = data[0]
    required_fields = [
        "ticker", "name", "market", "price", "mktcap_b",
        "rev_growth_yoy", "profit_growth_yoy", "fwd_rev_growth",
        "rev_history", "gross_margin", "pe_trailing", "pe_forward", "peg",
        "from_52w_high_pct", "price_52w_low", "price_52w_high",
        "capex_history", "capex_trend",
        "analyst_target_mean", "analyst_count", "analyst_upside_pct",
        "insider_signal", "insider_net_3m_m", "profit_quality",
        "data_quality", "warnings", "fetch_error",
    ]
    for field in required_fields:
        assert field in s, f"缺少字段: {field}"
    print(f"PASS test_json_structure_complete  quality={s['data_quality']}")

if __name__ == "__main__":
    test_fetch_meta()
    test_fetch_multiple()
    test_invalid_ticker_no_crash()
    test_json_structure_complete()
    print("\n_fetch_us.py 集成测试全部通过")
