#!/usr/bin/env python3
"""
股票价格位置检查 —— 任何估值分析前必须先运行
输出：当前价、52周高低、历史涨幅、距高点距离
"""
import sys, io, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import yfinance as yf

def price_context(tickers):
    print()
    print('=' * 90)
    print('  股票价格位置（实时数据，分析前必读）')
    print('  知识截止：2025-08，以下数据均为实时查询')
    print('=' * 90)
    print(f"  {'代码':<6} {'当前价':>8} {'52W低':>8} {'52W高':>8} {'距高点':>7} {'1年涨幅':>8} {'3年低点':>8} {'3年涨幅':>8} {'位置判断'}")
    print('  ' + '-' * 86)

    for tk in tickers:
        try:
            s    = yf.Ticker(tk)
            info = s.info
            hist1y = s.history(period='1y')
            hist3y = s.history(period='3y')

            price   = float(info.get('currentPrice') or info.get('regularMarketPrice') or 0)
            w52_low = float(info.get('fiftyTwoWeekLow')  or hist1y['Close'].min())
            w52_high= float(info.get('fiftyTwoWeekHigh') or hist1y['Close'].max())

            from_high_1y = (price / w52_high - 1) * 100
            gain_1y      = (price / hist1y['Close'].iloc[0] - 1) * 100 if len(hist1y) > 0 else None

            low_3y  = hist3y['Close'].min() if len(hist3y) > 0 else None
            gain_3y = (price / low_3y - 1) * 100 if low_3y else None

            # 位置判断
            if from_high_1y >= -5:
                pos = '历史高位 ⚠'
            elif from_high_1y >= -20:
                pos = '高位回调'
            elif from_high_1y >= -40:
                pos = '中间区域'
            else:
                pos = '低位区间'

            g1  = f"+{gain_1y:.0f}%"  if gain_1y  else 'N/A'
            g3  = f"+{gain_3y:.0f}%"  if gain_3y  else 'N/A'
            l3  = f"${low_3y:.0f}"    if low_3y   else 'N/A'
            fh  = f"{from_high_1y:.1f}%"

            print(f"  {tk:<6} ${price:>7.2f} ${w52_low:>7.2f} ${w52_high:>7.2f} "
                  f"{fh:>7} {g1:>8} {l3:>8} {g3:>8}  {pos}")

        except Exception as e:
            print(f"  {tk:<6} 获取失败: {e}")

    print()
    print('  说明：')
    print('  · 距高点 = 当前价距52周最高点的距离，>-5% 视为高位')
    print('  · 3年涨幅 = 从3年最低点到现在，反映本轮行情幅度')
    print('  · 历史高位的股票，即使PEG低也需谨慎——市场已充分定价')
    print('=' * 90)

if __name__ == '__main__':
    tickers = sys.argv[1:] if len(sys.argv) > 1 else \
        ['NVDA', 'AMD', 'MU', 'MSFT', 'META', 'GOOGL', 'AMZN', 'AMAT', 'LRCX', 'COHR', 'ISRG', 'TER']
    price_context(tickers)
