#!/usr/bin/env python3
"""
A股历史日线数据获取 - 多数据源 + 本地缓存
多数据源优先级：东财 → 新浪 → Tushare Pro（已配置时）
缓存策略：同代码+同日期范围，当天内直接读缓存不重请求
"""
import os
import time
import random
import logging
import hashlib
import pandas as pd
from functools import wraps
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s', datefmt='%H:%M:%S')
logger = logging.getLogger(__name__)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(SCRIPT_DIR, 'data', 'hist')
os.makedirs(CACHE_DIR, exist_ok=True)

TUSHARE_TOKEN = os.environ.get('TUSHARE_TOKEN', None)
TUSHARE_AVAILABLE = False
if TUSHARE_TOKEN:
    try:
        import tushare as ts
        ts.set_token(TUSHARE_TOKEN)
        pro = ts.pro_api()
        TUSHARE_AVAILABLE = True
        logger.info("✅ Tushare Pro 已配置")
    except Exception as e:
        logger.warning(f"Tushare 初始化失败: {e}")

UA_AVAILABLE = False
try:
    from fake_useragent import UserAgent
    ua = UserAgent()
    UA_AVAILABLE = True
    logger.info("✅ fake_useragent 可用")
except ImportError:
    logger.warning("fake_useragent 未安装")


def cache_path(code, start, end):
    key = f"{code}{start}{end}"
    h = hashlib.md5(key.encode()).hexdigest()[:12]
    return os.path.join(CACHE_DIR, f"{code}_{h}.csv")


def read_cache(code, start, end, max_age_days=1):
    path = cache_path(code, start, end)
    if not os.path.exists(path):
        return None
    mtime = os.path.getmtime(path)
    age_days = (time.time() - mtime) / 86400
    if age_days > max_age_days:
        logger.info(f"缓存已过期({age_days:.1f}天)，重新请求: {code}")
        return None
    df = pd.read_csv(path, parse_dates=['日期'])
    logger.info(f"📦 读取缓存: {code} {start}~{end} ({len(df)}行)")
    return df


def write_cache(df, code, start, end):
    path = cache_path(code, start, end)
    df.to_csv(path, index=False)
    logger.info(f"💾 缓存写入: {path}")


def retry_exponential(max_retries=3, base_delay=1.0):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries + 1):
                try:
                    result = func(*args, **kwargs)
                    if isinstance(result, pd.DataFrame) and result.empty:
                        raise ValueError("空DataFrame，重试")
                    return result
                except Exception as e:
                    if attempt == max_retries:
                        logger.error(f"[{func.__name__}] 达到最大重试次数: {e}")
                        raise
                    delay = base_delay * (2 ** attempt)
                    logger.warning(f"[{func.__name__}] 第{attempt+1}次失败，{delay:.1f}s后重试: {e}")
                    time.sleep(delay)
        return wrapper
    return decorator


@retry_exponential(max_retries=3, base_delay=1.0)
def fetch_from_eastmoney(symbol, start, end):
    import akshare as ak
    logger.info(f"[东财] 请求 {symbol} {start}~{end}")
    df = ak.stock_zh_a_hist(symbol=symbol, period='daily', start_date=start, end_date=end, adjust='qfq')
    logger.info(f"[东财] ✅ {symbol} 成功 {len(df)}行")
    return df


@retry_exponential(max_retries=3, base_delay=1.0)
def fetch_from_sina(symbol, start, end):
    import akshare as ak
    logger.info(f"[新浪] 请求 {symbol} {start}~{end}")
    prefix = 'sh' if symbol.startswith('6') else 'sz'
    df = ak.stock_zh_a_daily(symbol=f'{prefix}{symbol}', start_date=start.replace('-', ''), end_date=end.replace('-', ''))
    df = df.rename(columns={
        'date': '日期', 'open': '开盘', 'high': '最高', 'low': '最低',
        'close': '收盘', 'volume': '成交量', 'outstanding_share': '流通股',
        'turnover': '换手率'
    })
    logger.info(f"[新浪] ✅ {symbol} 成功 {len(df)}行")
    return df


def fetch_from_tushare(symbol, start, end):
    if not TUSHARE_AVAILABLE:
        raise RuntimeError("TUSHARE_TOKEN 未配置")
    import tushare as ts
    market = 'SH' if symbol.startswith(('6', '9')) else 'SZ'
    ts_code = f"{symbol}.{market}"
    df = pro.daily(ts_code=ts_code, start_date=start.replace('-', ''), end_date=end.replace('-', ''))
    df['日期'] = pd.to_datetime(df['trade_date'])
    df = df.sort_values('日期').reset_index(drop=True)
    df = df.rename(columns={'vol': '成交量', 'amount': '成交额'})
    logger.info(f"[Tushare] ✅ {symbol} 成功 {len(df)}行")
    return df


def get_stock_hist(symbol, start_date=None, end_date=None, max_retries=3, force_refresh=False):
    end_date = end_date or datetime.today().strftime('%Y-%m-%d')
    start_date = start_date or (datetime.today() - timedelta(days=35)).strftime('%Y-%m-%d')

    cache_start = start_date.replace('-', '')
    cache_end = end_date.replace('-', '')

    if not force_refresh:
        cached = read_cache(symbol, cache_start, cache_end, max_age_days=1)
        if cached is not None:
            return cached

    sources = [
        ('新浪', lambda: fetch_from_sina.__wrapped__(symbol, start_date, end_date)),
        ('东财', lambda: fetch_from_eastmoney.__wrapped__(symbol, cache_start, cache_end)),
    ]
    if TUSHARE_AVAILABLE:
        sources.append(('Tushare', lambda: fetch_from_tushare(symbol, start_date, end_date)))

    last_err = None
    for name, fetch_fn in sources:
        try:
            @retry_exponential(max_retries=max_retries, base_delay=1.0)
            def _fetch():
                return fetch_fn()
            df = _fetch()
            if df is not None and not df.empty:
                write_cache(df, symbol, cache_start, cache_end)
                return df
        except Exception as e:
            last_err = e
            logger.warning(f"[{name}] 最终失败，切换下一数据源: {e}")
            continue

    logger.error(f"❌ 全部数据源失败: {last_err}")
    return None


if __name__ == "__main__":
    stocks = [('贵州茅台', '600519'), ('中国巨石', '600176')]
    for name, code in stocks:
        logger.info(f"处理: {name}({code})")
        df = get_stock_hist(code)
        if df is not None:
            latest = df.iloc[-1]
            chg = latest.get('涨跌幅', '')
            chg_str = f" 涨跌幅={chg}%" if chg != '' else ''
            logger.info(f"OK {name}: {latest['日期']} 收盘={latest.get('收盘')}{chg_str}")
        time.sleep(random.uniform(12, 20))
