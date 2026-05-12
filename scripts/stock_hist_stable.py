#!/usr/bin/env python3
"""AKShare A股历史日线数据 - 稳定性增强版"""
import random
import time
import logging
import os
from functools import wraps

# 国内数据源不走代理直连
os.environ['NO_PROXY'] = 'eastmoney.com,push2his.eastmoney.com,sinajs.cn,sina.com.cn'
os.environ['no_proxy'] = 'eastmoney.com,push2his.eastmoney.com,sinajs.cn,sina.com.cn'

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s', datefmt='%H:%M:%S')
logger = logging.getLogger(__name__)

UA_AVAILABLE = False
try:
    from fake_useragent import UserAgent
    ua = UserAgent()
    UA_AVAILABLE = True
except ImportError:
    logger.warning("fake_useragent 未安装")


def retry_exponential(max_retries=3, base_delay=1.0):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries + 1):
                try:
                    result = func(*args, **kwargs)
                    import pandas as pd
                    if isinstance(result, pd.DataFrame) and result.empty:
                        raise ValueError("空DataFrame，重试")
                    return result
                except Exception as e:
                    if attempt == max_retries:
                        logger.error(f"[{func.__name__}] 达到最大重试次数: {e}")
                        raise
                    delay = base_delay * (2 ** attempt)
                    logger.warning(f"[{func.__name__}] 第{attempt+1}次失败，{delay:.1f}秒后重试: {e}")
                    time.sleep(delay)
        return wrapper
    return decorator


@retry_exponential(max_retries=3, base_delay=1.0)
def fetch_sina(symbol, start_date, end_date):
    import akshare as ak
    prefix = 'sh' if symbol.startswith('6') else 'sz'
    logger.info(f"[新浪] 请求 {prefix}{symbol} {start_date}~{end_date}")
    df = ak.stock_zh_a_daily(symbol=f'{prefix}{symbol}', start_date=start_date, end_date=end_date)
    df = df.rename(columns={
        'date': '日期', 'open': '开盘', 'high': '最高', 'low': '最低',
        'close': '收盘', 'volume': '成交量', 'outstanding_share': '流通股',
        'turnover': '换手率'
    })
    logger.info(f"[新浪] ✅ {symbol} {len(df)}行")
    return df


@retry_exponential(max_retries=3, base_delay=1.0)
def fetch_eastmoney(symbol, start_date, end_date):
    import akshare as ak
    logger.info(f"[东财] 请求 {symbol} {start_date}~{end_date}")
    df = ak.stock_zh_a_hist(symbol=symbol, period='daily', start_date=start_date, end_date=end_date, adjust='qfq')
    logger.info(f"[东财] ✅ {symbol} {len(df)}行")
    return df


def get_stock_hist(symbol, start_date=None, end_date=None):
    from datetime import datetime, timedelta

    if end_date is None:
        end_date = datetime.today().strftime('%Y%m%d')
    if start_date is None:
        start_date = (datetime.today() - timedelta(days=35)).strftime('%Y%m%d')

    # 新浪优先，东财备用
    for name, fn in [('新浪', fetch_sina), ('东财', fetch_eastmoney)]:
        try:
            return fn(symbol, start_date, end_date)
        except Exception as e:
            logger.warning(f"[{name}] 失败，切换下一源: {e}")
    raise RuntimeError(f"{symbol} 所有数据源均失败")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, 'D:/project')
    from stocks_config import STOCKS
    stocks = STOCKS
    for name, code in stocks.items():
        try:
            df = get_stock_hist(code)
            latest = df.iloc[-1]
            chg = latest.get('涨跌幅', '')
            chg_str = f" 涨跌幅={chg}%" if chg != '' else ''
            logger.info(f"✅ {name}: {latest['日期']} 收盘={latest['收盘']}{chg_str}")
        except Exception as e:
            logger.error(f"❌ {name} 最终失败: {e}")
        time.sleep(random.uniform(10, 15))
