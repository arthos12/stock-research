"""_score.py 单元测试 — 先写测试，再写实现"""
import sys
sys.path.insert(0, "D:/project")
sys.path.insert(0, "D:/project/scripts")

from _score import score_stock, compute_peg_upside, grade

WEIGHTS = {
    "peg":            {"max": 3.0, "thresholds": [0.8, 1.5, 2.5]},
    "rev_growth":     {"max": 2.0, "thresholds": [0.50, 0.20, 0.05]},
    "gross_margin":   {"max": 2.0, "thresholds": [0.40, 0.20, 0.15]},
    "profit_quality": {"max": 1.0},
    "price_position": {"max": 1.0, "thresholds": [-0.40, -0.20, -0.05]},
    "capex_bonus":    0.5,
    "insider_bonus":  0.5,
}

def test_perfect_us_stock():
    """满分股票：PEG低 + 高增速 + 高毛利 + 利润质量高 + 低位 + Capex增 + 内威买"""
    stock = {
        "peg": 0.5,
        "rev_growth_yoy": 0.80,
        "profit_growth_yoy": 1.20,
        "gross_margin": 0.75,
        "from_52w_high_pct": -0.45,
        "capex_trend": "increasing",
        "insider_signal": "buying",
        "price": 100.0,
        "warnings": [],
    }
    result = score_stock(stock, WEIGHTS)
    assert result["score"] == 10.0, f"期望10.0，得到{result['score']}"
    assert result["grade"] == "蓝-低洼"
    print("PASS test_perfect_us_stock")

def test_peg_thresholds():
    """PEG 各档位分值正确"""
    def s(peg):
        return score_stock({"peg": peg, "rev_growth_yoy": None, "profit_growth_yoy": None,
                             "gross_margin": None, "from_52w_high_pct": None,
                             "capex_trend": None, "insider_signal": None,
                             "price": 100.0, "warnings": []}, WEIGHTS)["score"]
    assert s(0.5) == 3.0,  f"PEG=0.5 应得3.0，得{s(0.5)}"
    assert s(1.0) == 2.0,  f"PEG=1.0 应得2.0，得{s(1.0)}"
    assert s(2.0) == 1.0,  f"PEG=2.0 应得1.0，得{s(2.0)}"
    assert s(3.0) == 0.0,  f"PEG=3.0 应得0.0，得{s(3.0)}"
    assert s(None) == 0.0, f"PEG=None 应得0.0，得{s(None)}"
    print("PASS test_peg_thresholds")

def test_no_hard_exclusion_low_margin():
    """毛利率<15% 不排除，只给0分并加警告"""
    stock = {
        "peg": 0.5, "rev_growth_yoy": 0.8, "profit_growth_yoy": 1.0,
        "gross_margin": 0.10,  # < 15%
        "from_52w_high_pct": -0.5,
        "capex_trend": None, "insider_signal": None,
        "price": 100.0, "warnings": [],
    }
    result = score_stock(stock, WEIGHTS)
    # 毛利率得0，但其他分仍然计入
    assert result["score"] > 0, "低毛利公司不应被完全排除（仍有其他指标得分）"
    assert any("低毛利" in w for w in result["warnings"]), "应有低毛利警告"
    print("PASS test_no_hard_exclusion_low_margin")

def test_peg_upside_formula():
    """PEG公允价 = price / peg，upside = 1/peg - 1"""
    upside = compute_peg_upside(price=540.0, peg=0.51)
    assert abs(upside - (1/0.51 - 1)) < 0.001, f"META PEG=0.51 upside 计算错误: {upside}"

    upside_high = compute_peg_upside(price=100.0, peg=3.09)
    assert upside_high < 0, "PEG>1 的公允价应低于当前价（负值）"

    assert compute_peg_upside(price=100.0, peg=None) is None
    print("PASS test_peg_upside_formula")

def test_grade_boundaries():
    """评级边界值正确"""
    assert grade(8.0) == "蓝-低洼"
    assert grade(7.9) == "绿-合理"
    assert grade(6.0) == "绿-合理"
    assert grade(5.9) == "黄-观察"
    assert grade(4.0) == "黄-观察"
    assert grade(3.9) == "红-规避"
    print("PASS test_grade_boundaries")

def test_profit_quality_bonus():
    """利润增速 > 营收增速时得满分，反之得0"""
    base = {"peg": None, "gross_margin": None, "from_52w_high_pct": None,
            "capex_trend": None, "insider_signal": None, "price": 100.0, "warnings": []}
    high = score_stock({**base, "rev_growth_yoy": 0.20, "profit_growth_yoy": 0.35}, WEIGHTS)
    low  = score_stock({**base, "rev_growth_yoy": 0.35, "profit_growth_yoy": 0.10}, WEIGHTS)
    assert high["score"] > low["score"], "利润增速>营收增速应得更高分"
    print("PASS test_profit_quality_bonus")

def test_capex_and_insider_bonus():
    """Capex increasing 和 insider buying 各加0.5分"""
    base = {"peg": None, "rev_growth_yoy": None, "profit_growth_yoy": None,
            "gross_margin": None, "from_52w_high_pct": None, "price": 100.0, "warnings": []}
    no_bonus  = score_stock({**base, "capex_trend": None, "insider_signal": None}, WEIGHTS)
    capex_only = score_stock({**base, "capex_trend": "increasing", "insider_signal": None}, WEIGHTS)
    both = score_stock({**base, "capex_trend": "increasing", "insider_signal": "buying"}, WEIGHTS)
    assert capex_only["score"] == no_bonus["score"] + 0.5
    assert both["score"] == no_bonus["score"] + 1.0
    print("PASS test_capex_and_insider_bonus")

if __name__ == "__main__":
    test_peg_thresholds()
    test_perfect_us_stock()
    test_no_hard_exclusion_low_margin()
    test_peg_upside_formula()
    test_grade_boundaries()
    test_profit_quality_bonus()
    test_capex_and_insider_bonus()
    print("\n所有测试通过 ✅")
