#!/usr/bin/env python3
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import yfinance as yf

mu = yf.Ticker('MU')
hist = mu.history(period='3y', interval='1mo')
hist.index = hist.index.tz_localize(None)

print('MU 近3年月度收盘价')
print('-' * 35)
for dt, row in hist.iterrows():
    print(f'{dt.strftime("%Y-%m")}  ${row["Close"]:.2f}')

low    = hist['Close'].min()
low_dt = hist['Close'].idxmin()
high   = hist['Close'].max()
high_dt= hist['Close'].idxmax()
latest = hist['Close'].iloc[-1]

print()
print(f'3年最低: {low_dt.strftime("%Y-%m")}  ${low:.2f}')
print(f'3年最高: {high_dt.strftime("%Y-%m")}  ${high:.2f}')
print(f'当前:    {hist.index[-1].strftime("%Y-%m")}  ${latest:.2f}')
print()
print(f'低点→高点: +{(high/low-1)*100:.1f}%')
print(f'低点→现在: +{(latest/low-1)*100:.1f}%')
print(f'高点→现在:  {(latest/high-1)*100:.1f}%')
