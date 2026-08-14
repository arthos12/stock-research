# -*- coding: utf-8 -*-
"""
qimen_monthly.py — 奇门遁甲月度指数预测入口脚本（v13 新架构）

架构：
  - 第一层：qimen_core_engine.py（语义解释 + 基础参数，不做评分决策）
  - 第二层：qimen_asset_adapter.py（唯一决策中心：评分 + 方向 + 外部过滤）

本脚本职责：
  1. 解析命令行参数。
  2. 调用 QimenAssetAdapter 执行回测/预测。
  3. 打印报告、保存 JSON、更新概率校准。

所有评分逻辑已迁移到资产适配层，核心引擎只提供原始盘面数据。
"""
import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))
from qimen_core_engine import QimenCoreEngine
from qimen_asset_adapter import (
    QimenAssetAdapter,
    load_prices,
    parse_month_range,
    iter_months,
    get_actual_return,
    actual_direction,
    verdict,
    hit_rate,
    directional_accuracy,
    analyze_errors,
    build_calibration,
    load_calibration,
    save_calibration,
    attach_probabilities,
)

# 兼容旧脚本的常量
INDEX_NAMES = {
    "sh000001": "上证指数",
    "sh000688": "科创50",
    "sz399006": "创业板指",
    "sh000300": "沪深300",
}

INDEX_BASE_PALACE = {
    "sh000001": 2,   # 坤土
    "sh000688": 9,   # 离火
    "sz399006": 9,   # 离火
    "sh000300": 6,   # 乾金
}

# 实际方向阈值（v8 默认 ±2%）
THRESHOLD = 2.0


# ----------------------------------------------------------------------
# 报告输出
# ----------------------------------------------------------------------
def _disp(d):
    """显示方向：震荡 → 横盘"""
    return "横盘" if d == "震荡" else d


def print_report(backtest_results, forecast_results, asset_ids):
    """打印完整报告"""
    print(f"\n{'='*90}")
    print(f"奇门遁甲月度指数预测报告")
    print(f"{'='*90}")

    if backtest_results:
        print("\n【回测命中率】")
        hr = hit_rate(backtest_results)
        da, da_n = directional_accuracy(backtest_results)
        print(f"  综合命中率: {hr*100:.1f}% (n={len(backtest_results)})")
        print(f"  方向准确率: {da*100:.1f}% (n={da_n}, 只看非横盘预测)")
        print(f"  HIT: {sum(1 for r in backtest_results if r['verdict']=='HIT')} | "
              f"HALF: {sum(1 for r in backtest_results if r['verdict']=='HALF')} | "
              f"MISS: {sum(1 for r in backtest_results if r['verdict']=='MISS')}")

        print("\n  分指数命中率:")
        for asset_id in asset_ids:
            sub = [r for r in backtest_results if r.get("asset_id") == asset_id]
            if not sub:
                continue
            hr_sym = hit_rate(sub)
            da_sym, da_n_sym = directional_accuracy(sub)
            print(f"    {sub[0]['name']:<10} 综合{hr_sym*100:5.1f}% | 方向{da_sym*100:5.1f}%(n={da_n_sym})")

        print("\n【回测逐月明细】")
        print(f"{'月份':<10}{'指数':<10}{'月柱':<8}{'用神宫':<8}{'门':<6}{'预测':<6}{'评分':<6}{'标签':<10}{'实际':<6}{'收益':<8}{'判定':<6}{'四害'}")
        for r in backtest_results:
            aff = ",".join(r.get("afflictions", [])) if r.get("afflictions") else "无"
            ret_str = f"{r['actual_return']:+.1f}%" if r.get('actual_return') is not None else "N/A"
            print(f"{r.get('month_key', ''):<10}{r.get('name', ''):<10}{r.get('month_pillar', ''):<8}{r.get('yongshen_palace', ''):<8}"
                  f"{r.get('door') or '-':<6}{_disp(r.get('predicted', '')):<6}{r.get('score_0_10', ''):<6}{r.get('rating_label', ''):<10}"
                  f"{_disp(r.get('actual', '')) or 'N/A':<6}{ret_str:<8}{r.get('verdict', ''):<6}{aff}")

    if forecast_results:
        print("\n【未来预测】")
        print(f"{'月份':<10}{'指数':<10}{'月柱':<8}{'用神宫':<8}{'门':<6}{'预测':<6}{'评分':<6}{'标签':<10}{'P(涨)':<7}{'P(跌)':<7}{'四害'}")
        for r in forecast_results:
            aff = ",".join(r.get("afflictions", [])) if r.get("afflictions") else "无"
            p_up = r.get("p_up", 0.0)
            p_down = r.get("p_down", 0.0)
            print(f"{r.get('month_key', ''):<10}{r.get('name', ''):<10}{r.get('month_pillar', ''):<8}{r.get('yongshen_palace', ''):<8}"
                  f"{r.get('door') or '-':<6}{_disp(r.get('direction', '')):<6}{r.get('score_0_10', ''):<6}{r.get('rating_label', ''):<10}"
                  f"{p_up*100:>5.0f}% {p_down*100:>5.0f}% {aff}")

    if backtest_results:
        analysis = analyze_errors(backtest_results)
        print("\n【问题分析】")
        print(f"  总样本: {analysis['total']}")
        print(f"  错误分布: 假多（预测涨实际跌）{analysis['false_bull']} | "
              f"假空（预测跌实际涨）{analysis['false_bear']} | "
              f"震荡误判为方向{analysis['false_sideways']} | "
              f"方向误判为震荡{analysis['missed_direction']}")

        print("\n  分用神宫五行命中率:")
        for elem, stat in sorted(analysis["by_month_elem"].items()):
            hr_elem = (stat["hit"] + 0.5 * stat["half"]) / stat["total"] if stat["total"] else 0
            print(f"    {elem}宫: {hr_elem*100:5.1f}% (HIT={stat['hit']} HALF={stat['half']} MISS={stat['miss']})")

        print(f"\n  四害影响:")
        print(f"    有四害: {analysis['with_affliction_hit_rate']*100:.1f}% (n={analysis['with_affliction_n']})")
        print(f"    无四害: {analysis['without_affliction_hit_rate']*100:.1f}% (n={analysis['without_affliction_n']})")

        print("\n  主要问题诊断:")
        if analysis["false_bull"] >= analysis["false_bear"] and analysis["false_bull"] > 0:
            print("    - 模型偏乐观：预测涨但实际跌的次数较多，可能用神宫吉门判断过宽")
        if analysis["false_bear"] > analysis["false_bull"] and analysis["false_bear"] > 0:
            print("    - 模型偏悲观：预测跌但实际涨的次数较多，可能四害扣分过重")
        if analysis["false_sideways"] > 0:
            print("    - 震荡预测遗漏方向：中性门（杜/景）在趋势月中容易被误判")
        if analysis["missed_direction"] > 0:
            print("    - 方向预测被震荡稀释：小涨小跌月被归为震荡，方向预测过于激进")
        if analysis["with_affliction_hit_rate"] < analysis["without_affliction_hit_rate"]:
            print("    - 四害信号总体有效：有四害时命中率更低，说明四害作为风险信号有价值")
        else:
            print("    - 四害信号不稳定：有四害时命中率反而更高，需重新校准四害权重")

    print("\n【校验提醒】")
    print("  以上术数输出必须叠加宏观流动性、估值、技术面、基本面交叉验证，不可单独交易。")
    print(f"{'='*90}\n")


# ----------------------------------------------------------------------
# 主入口
# ----------------------------------------------------------------------
def main():
    import argparse
    parser = argparse.ArgumentParser(description="奇门遁甲月度指数预测（v13 新架构）")
    parser.add_argument("--backtest", type=str, help="回测范围，如 2025-01,2026-07")
    parser.add_argument("--forecast", type=str, help="预测范围，如 2026-08,2027-12")
    parser.add_argument("--symbols", type=str, default=None,
                        help="资产代码，逗号分隔（覆盖 --focus）")
    parser.add_argument("--focus", type=str, default="growth",
                        choices=["all", "growth", "large"],
                        help="预测聚焦：all=全部资产, growth=科创50+创业板（默认）, large=上证+沪深300")
    parser.add_argument("--threshold", type=float, default=2.0,
                        help="实际方向阈值（默认±2.0%%）")
    parser.add_argument("--output", type=str, help="输出 JSON 文件路径")
    parser.add_argument("--month-start", type=str, default="fixed",
                        choices=["fixed", "solar_term"],
                        help="月起盘方式：fixed=自然月15日（默认）, solar_term=节气月")
    parser.add_argument("--config-dir", type=str, default="data/config/assets",
                        help="资产配置目录")
    args = parser.parse_args()

    global THRESHOLD
    THRESHOLD = args.threshold

    # 实例化资产适配器
    prices = load_prices()
    adapter = QimenAssetAdapter(config_dir=args.config_dir, prices=prices)

    # 确定资产列表
    if args.symbols:
        asset_ids = [s.strip() for s in args.symbols.split(",") if s.strip()]
    elif args.focus == "growth":
        asset_ids = ["sh000688", "sz399006"]
    elif args.focus == "large":
        asset_ids = ["sh000001", "sh000300"]
    else:
        asset_ids = adapter.list_assets()

    # 注册不存在的资产时报错
    missing = [a for a in asset_ids if a not in adapter.list_assets()]
    if missing:
        print(f"错误：以下资产未在 {args.config_dir} 中配置: {missing}")
        print(f"已配置资产: {adapter.list_assets()}")
        sys.exit(1)

    backtest_results = []
    forecast_results = []

    if args.backtest:
        start, end = parse_month_range(args.backtest)
        backtest_results = adapter.run_backtest(
            start, end, prices, asset_ids=asset_ids,
            month_start=args.month_start,
        )
        calibration = build_calibration(backtest_results)
        if calibration:
            save_calibration(calibration)
            print(f"概率校准已保存: data/qimen_probability_calibration.json ({len(calibration)} 个标签)")

    if args.forecast:
        start, end = parse_month_range(args.forecast)
        forecast_results = adapter.run_forecast(
            start, end, asset_ids=asset_ids,
            month_start=args.month_start,
        )
        calibration = load_calibration()
        if calibration:
            forecast_results = attach_probabilities(forecast_results, calibration)

    print_report(backtest_results, forecast_results, asset_ids)

    if args.output:
        result = {
            "backtest": backtest_results,
            "forecast": forecast_results,
            "meta": {
                "script_name": "qimen_monthly.py",
                "script_version": "v13",
                "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "month_start": args.month_start,
                "threshold": args.threshold,
                "focus": args.focus,
                "symbols": asset_ids,
                "architecture": "qimen_core_engine (语义) + qimen_asset_adapter (决策)",
            },
        }
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"结果已保存: {args.output}")


if __name__ == "__main__":
    main()
