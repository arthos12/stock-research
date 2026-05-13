#!/usr/bin/env python3
"""K线技术指标 — 纯计算模块，无网络，无 I/O。
接收 DataFrame (columns: open/high/low/close/volume)，返回指标 dict。
可被 _fetch_a.py / _fetch_us.py 直接 import。
"""
import sys
import pandas as pd
import numpy as np


def compute_kline(df: pd.DataFrame, current_price: float = None) -> dict:
    """
    df: 日线 DataFrame，需含 close/high/low/volume 列（英文列名）。
    current_price: 当前价格，默认用最近收盘价。
    返回技术指标 dict。
    """
    if df is None or df.empty:
        return _empty_result()

    # 列名兼容：英文 "close"/"high"/"low"/"volume" 或中文
    col_map = {}
    for en, cns in [("close", ["close", "Close", "收盘"]),
                     ("high",  ["high", "High", "最高"]),
                     ("low",   ["low", "Low", "最低"]),
                     ("volume",["volume", "Volume", "成交量"])]:
        for cn in cns:
            if cn in df.columns:
                col_map[en] = cn
                break

    close = df[col_map["close"]].astype(float)
    high  = df[col_map["high"]].astype(float)
    low   = df[col_map["low"]].astype(float)
    vol   = df[col_map["volume"]].astype(float)
    price = current_price if current_price else float(close.iloc[-1])

    r = {}
    _compute_ma(r, close, price)
    _compute_macd(r, close)
    _compute_rsi(r, close)
    _compute_bollinger(r, close, price)
    _compute_volume(r, vol)
    _compute_trend(r, close)

    r["price"] = round(price, 2)
    r["latest_close"] = round(float(close.iloc[-1]), 2)
    r["days"] = len(close)
    return r


def _empty_result() -> dict:
    return {
        "price": None, "days": 0,
        "ma20": None, "ma60": None, "ma120": None,
        "ma_position": "N/A",
        "macd_dif": None, "macd_dea": None, "macd_hist": None,
        "macd_signal": "N/A",
        "rsi14": None, "rsi_signal": "N/A",
        "boll_upper": None, "boll_mid": None, "boll_lower": None,
        "boll_position": "N/A", "boll_pct_b": None,
        "vol_ratio": None, "vol_signal": "N/A",
        "trend": "N/A",
    }


def _compute_ma(r, close, price):
    r["ma20"]  = round(float(close.tail(20).mean()), 2)  if len(close) >= 20  else None
    r["ma60"]  = round(float(close.tail(60).mean()), 2)  if len(close) >= 60  else None
    r["ma120"] = round(float(close.tail(120).mean()), 2) if len(close) >= 120 else None

    parts = []
    if r["ma20"] and price > r["ma20"]: parts.append(">MA20")
    elif r["ma20"]: parts.append("<MA20")
    if r["ma60"] and price > r["ma60"]: parts.append(">MA60")
    elif r["ma60"]: parts.append("<MA60")
    if r["ma120"] and price > r["ma120"]: parts.append(">MA120")
    elif r["ma120"]: parts.append("<MA120")
    r["ma_position"] = " ".join(parts) if parts else "N/A"


def _compute_macd(r, close):
    """MACD(12,26,9) — 金叉/死叉判断"""
    if len(close) < 35:
        return
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    dif = ema12 - ema26
    dea = dif.ewm(span=9, adjust=False).mean()
    hist = (dif - dea) * 2

    r["macd_dif"]  = round(float(dif.iloc[-1]), 4)
    r["macd_dea"]  = round(float(dea.iloc[-1]), 4)
    r["macd_hist"] = round(float(hist.iloc[-1]), 4)

    # 金叉/死叉：最近两天 DIF 上穿/下穿 DEA
    if len(dif) >= 2:
        prev_dif, prev_dea = float(dif.iloc[-2]), float(dea.iloc[-2])
        cur_dif, cur_dea   = r["macd_dif"], r["macd_dea"]
        if prev_dif <= prev_dea and cur_dif > cur_dea:
            r["macd_signal"] = "golden_cross"
        elif prev_dif >= prev_dea and cur_dif < cur_dea:
            r["macd_signal"] = "death_cross"
        elif cur_dif > cur_dea:
            r["macd_signal"] = "bullish"
        else:
            r["macd_signal"] = "bearish"


def _compute_rsi(r, close, period=14):
    """RSI14 + 超买超卖判断"""
    if len(close) < period + 1:
        return
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = (-delta).clip(lower=0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    # Use smoothed (Wilder) RSI for later periods
    for i in range(period, len(avg_gain)):
        avg_gain.iloc[i] = (avg_gain.iloc[i-1] * (period - 1) + gain.iloc[i]) / period
        avg_loss.iloc[i] = (avg_loss.iloc[i-1] * (period - 1) + loss.iloc[i]) / period
    avg_loss = avg_loss.replace(0, np.nan)
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    rsi = rsi.fillna(100.0)  # no losses → RSI=100 (perfect uptrend)
    r["rsi14"] = round(float(rsi.iloc[-1]), 1) if not pd.isna(rsi.iloc[-1]) else None

    if r["rsi14"] is not None:
        if r["rsi14"] > 70:   r["rsi_signal"] = "overbought"
        elif r["rsi14"] < 30:  r["rsi_signal"] = "oversold"
        elif r["rsi14"] > 50:  r["rsi_signal"] = "bullish"
        else:                  r["rsi_signal"] = "bearish"


def _compute_bollinger(r, close, price, period=20):
    """布林带(20,2) + %B 位置"""
    if len(close) < period:
        return
    mid = close.rolling(window=period).mean()
    std = close.rolling(window=period).std()
    upper = mid + 2 * std
    lower = mid - 2 * std

    r["boll_mid"]   = round(float(mid.iloc[-1]), 2)
    r["boll_upper"] = round(float(upper.iloc[-1]), 2)
    r["boll_lower"] = round(float(lower.iloc[-1]), 2)

    band_range = r["boll_upper"] - r["boll_lower"]
    if band_range > 0:
        r["boll_pct_b"] = round((price - r["boll_lower"]) / band_range, 4)
        if r["boll_pct_b"] > 1.0:      r["boll_position"] = "above_upper"
        elif r["boll_pct_b"] > 0.8:    r["boll_position"] = "upper_zone"
        elif r["boll_pct_b"] > 0.2:    r["boll_position"] = "mid_zone"
        elif r["boll_pct_b"] > 0.0:    r["boll_position"] = "lower_zone"
        else:                           r["boll_position"] = "below_lower"
    else:
        r["boll_pct_b"] = None
        r["boll_position"] = "N/A"


def _compute_volume(r, vol):
    """成交量比：近5日均量 / 近20日均量"""
    if len(vol) < 20:
        return
    v5  = float(vol.tail(5).mean())
    v20 = float(vol.tail(20).mean())
    r["vol_ratio"] = round(v5 / v20, 2) if v20 > 0 else None
    if r["vol_ratio"] is not None:
        if r["vol_ratio"] > 2.0:    r["vol_signal"] = "extreme_volume"
        elif r["vol_ratio"] > 1.5:  r["vol_signal"] = "high_volume"
        elif r["vol_ratio"] > 0.7:  r["vol_signal"] = "normal"
        else:                       r["vol_signal"] = "low_volume"


def _compute_trend(r, close):
    """趋势：均线排列 + 近期方向"""
    if len(close) < 120:
        return
    ma20  = float(close.tail(20).mean())
    ma60  = float(close.tail(60).mean())
    ma120 = float(close.tail(120).mean())
    pct_20d = round(float(close.iloc[-1] / close.iloc[-20] - 1), 4) if len(close) >= 20 else None

    if ma20 > ma60 > ma120 and (pct_20d and pct_20d > 0):
        r["trend"] = "uptrend"
    elif ma20 < ma60 < ma120 and (pct_20d and pct_20d < 0):
        r["trend"] = "downtrend"
    elif pct_20d and abs(pct_20d) < 0.03:
        r["trend"] = "sideways"
    else:
        r["trend"] = "mixed"
    r["pct_20d"] = pct_20d
