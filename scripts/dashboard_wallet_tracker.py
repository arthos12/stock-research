"""
Dashboard Wallet Tracker
采集 BSC + ETH 链上交易数据，支持多地址
"""

import json
import os
import time
import requests
from datetime import datetime
from pathlib import Path

# ========== 配置 ==========
PROXY = {"http": "http://127.0.0.1:7897", "https": "http://127.0.0.1:7897"}

WALLETS = [
    {"id": "luge", "address": "0xd30903aa398fe2eb2391b6593be60695d50bd04b"},
    {"id": "addr2", "address": "0x3ff48aa3550935ef53b25f110ea7c926aae38ec3"},
]

OUTPUT_FILE = Path("D:/project/data/dashboard/wallets.json")

BSC_API_KEY = os.getenv("BSCSCAN_API_KEY")
ETH_API_KEY = os.getenv("ETHERSCAN_API_KEY")

# ========== API 封装 ==========

def fetch_bsc_txs(address: str, chain="BSC") -> dict:
    """获取 BSC 普通交易列表"""
    base_url = "https://api.bscscan.com/api"
    params = {
        "module": "account",
        "action": "txlist",
        "address": address,
        "startblock": 0,
        "endblock": 99999999,
        "sort": "desc",
        "apikey": BSC_API_KEY or "",
    }
    try:
        r = requests.get(base_url, params=params, proxies=PROXY, timeout=30)
        r.raise_for_status()
        data = r.json()
        if data.get("status") == "1":
            return {"txs": data.get("result", []), "error": None}
        else:
            msg = data.get("message", "unknown")
            return {"txs": [], "error": f"BSC txlist status={msg}"}
    except Exception as e:
        return {"txs": [], "error": str(e)}


def fetch_bsc_token_txs(address: str, chain="BSC") -> dict:
    """获取 BSC 代币转账列表"""
    base_url = "https://api.bscscan.com/api"
    params = {
        "module": "account",
        "action": "tokentx",
        "address": address,
        "startblock": 0,
        "endblock": 99999999,
        "sort": "desc",
        "apikey": BSC_API_KEY or "",
    }
    try:
        r = requests.get(base_url, params=params, proxies=PROXY, timeout=30)
        r.raise_for_status()
        data = r.json()
        if data.get("status") == "1":
            return {"txs": data.get("result", []), "error": None}
        else:
            msg = data.get("message", "unknown")
            return {"txs": [], "error": f"BSC tokentx status={msg}"}
    except Exception as e:
        return {"txs": [], "error": str(e)}


def fetch_eth_txs(address: str, chain="ETH") -> dict:
    """获取 ETH 普通交易列表"""
    base_url = "https://api.etherscan.com/api"
    params = {
        "module": "account",
        "action": "txlist",
        "address": address,
        "startblock": 0,
        "endblock": 99999999,
        "sort": "desc",
        "apikey": ETH_API_KEY or "",
    }
    try:
        r = requests.get(base_url, params=params, proxies=PROXY, timeout=30)
        r.raise_for_status()
        data = r.json()
        if data.get("status") == "1":
            return {"txs": data.get("result", []), "error": None}
        else:
            msg = data.get("message", "unknown")
            return {"txs": [], "error": f"ETH txlist status={msg}"}
    except Exception as e:
        return {"txs": [], "error": str(e)}


def fetch_eth_token_txs(address: str, chain="ETH") -> dict:
    """获取 ETH 代币转账列表"""
    base_url = "https://api.etherscan.com/api"
    params = {
        "module": "account",
        "action": "tokentx",
        "address": address,
        "startblock": 0,
        "endblock": 99999999,
        "sort": "desc",
        "apikey": ETH_API_KEY or "",
    }
    try:
        r = requests.get(base_url, params=params, proxies=PROXY, timeout=30)
        r.raise_for_status()
        data = r.json()
        if data.get("status") == "1":
            return {"txs": data.get("result", []), "error": None}
        else:
            msg = data.get("message", "unknown")
            return {"txs": [], "error": f"ETH tokentx status={msg}"}
    except Exception as e:
        return {"txs": [], "error": str(e)}


# ========== Gas 价格获取 ==========

def fetch_crypto_price(coin_id: str) -> float:
    """通过 CoinGecko 获取加密货币 USD 价格"""
    try:
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd"
        r = requests.get(url, proxies=PROXY, timeout=30)
        r.raise_for_status()
        data = r.json()
        return float(data.get(coin_id, {}).get("usd", 0))
    except Exception:
        return 0.0


# ========== 解析工具 ==========

def parse_bsc_tx(tx: dict, gas_price_bnb: float) -> dict:
    """解析 BSC 交易为统一格式"""
    gas_used = int(tx.get("gasUsed", "0") or 0)
    gas_price_gwei = float(tx.get("gasPrice", "0") or 0) / 1e9
    gas_eth = gas_used * gas_price_gwei * 1e-9
    gas_usd = gas_eth * gas_price_bnb

    return {
        "hash": tx.get("hash", ""),
        "time": datetime.fromtimestamp(int(tx.get("timeStamp", "0")), tz=None).isoformat(),
        "from": tx.get("from", ""),
        "to": tx.get("to", ""),
        "value": tx.get("value", "0"),
        "gas_price_gwei": round(gas_price_gwei, 6),
        "gas_used": gas_used,
        "token_symbol": "",
        "token_decimals": 0,
        "token_transfer": False,
        "chain": "BSC",
        "explorer_url": f"https://bscscan.com/tx/{tx.get('hash', '')}",
        "gas_usd": round(gas_usd, 4),
    }


def parse_bsc_token_tx(tx: dict, gas_price_bnb: float) -> dict:
    """解析 BSC 代币转账为统一格式"""
    gas_used = int(tx.get("gasUsed", "0") or 0)
    gas_price_gwei = float(tx.get("gasPrice", "0") or 0) / 1e9
    gas_eth = gas_used * gas_price_gwei * 1e-9
    gas_usd = gas_eth * gas_price_bnb

    return {
        "hash": tx.get("hash", ""),
        "time": datetime.fromtimestamp(int(tx.get("timeStamp", "0")), tz=None).isoformat(),
        "from": tx.get("from", ""),
        "to": tx.get("to", ""),
        "value": tx.get("value", "0"),
        "gas_price_gwei": round(gas_price_gwei, 6),
        "gas_used": gas_used,
        "token_symbol": tx.get("tokenSymbol", ""),
        "token_decimals": int(tx.get("tokenDecimal", "0") or 0),
        "token_transfer": True,
        "chain": "BSC",
        "explorer_url": f"https://bscscan.com/tx/{tx.get('hash', '')}",
        "gas_usd": round(gas_usd, 4),
    }


def parse_eth_tx(tx: dict, gas_price_eth: float) -> dict:
    """解析 ETH 交易为统一格式"""
    gas_used = int(tx.get("gasUsed", "0") or 0)
    gas_price_gwei = float(tx.get("gasPrice", "0") or 0) / 1e9
    gas_eth = gas_used * gas_price_gwei * 1e-9
    gas_usd = gas_eth * gas_price_eth

    return {
        "hash": tx.get("hash", ""),
        "time": datetime.fromtimestamp(int(tx.get("timeStamp", "0")), tz=None).isoformat(),
        "from": tx.get("from", ""),
        "to": tx.get("to", ""),
        "value": tx.get("value", "0"),
        "gas_price_gwei": round(gas_price_gwei, 6),
        "gas_used": gas_used,
        "token_symbol": "",
        "token_decimals": 0,
        "token_transfer": False,
        "chain": "ETH",
        "explorer_url": f"https://etherscan.io/tx/{tx.get('hash', '')}",
        "gas_usd": round(gas_usd, 4),
    }


def parse_eth_token_tx(tx: dict, gas_price_eth: float) -> dict:
    """解析 ETH 代币转账为统一格式"""
    gas_used = int(tx.get("gasUsed", "0") or 0)
    gas_price_gwei = float(tx.get("gasPrice", "0") or 0) / 1e9
    gas_eth = gas_used * gas_price_gwei * 1e-9
    gas_usd = gas_eth * gas_price_eth

    return {
        "hash": tx.get("hash", ""),
        "time": datetime.fromtimestamp(int(tx.get("timeStamp", "0")), tz=None).isoformat(),
        "from": tx.get("from", ""),
        "to": tx.get("to", ""),
        "value": tx.get("value", "0"),
        "gas_price_gwei": round(gas_price_gwei, 6),
        "gas_used": gas_used,
        "token_symbol": tx.get("tokenSymbol", ""),
        "token_decimals": int(tx.get("tokenDecimal", "0") or 0),
        "token_transfer": True,
        "chain": "ETH",
        "explorer_url": f"https://etherscan.io/tx/{tx.get('hash', '')}",
        "gas_usd": round(gas_usd, 4),
    }


# ========== 单地址采集 ==========

def fetch_wallet(wallet: dict, bnb_price: float, eth_price: float) -> dict:
    """采集单个地址的 BSC + ETH 数据"""
    addr = wallet["address"]
    wid = wallet["id"]

    result = {
        "address": addr,
        "chains": {
            "BSC": {"txs": [], "total_txs": 0},
            "ETH": {"txs": [], "total_txs": 0},
        }
    }

    # ---- BSC ----
    if BSC_API_KEY:
        print(f"[{wid}] Fetching BSC txs for {addr[:10]}...")
        r1 = fetch_bsc_txs(addr)
        if r1["error"]:
            print(f"[{wid}] BSC txlist error: {r1['error']}")
        r2 = fetch_bsc_token_txs(addr)
        if r2["error"]:
            print(f"[{wid}] BSC tokentx error: {r2['error']}")

        txs = []
        for tx in r1.get("txs", []):
            txs.append(parse_bsc_tx(tx, bnb_price))
        for tx in r2.get("txs", []):
            txs.append(parse_bsc_token_tx(tx, bnb_price))

        # 按 time desc 去重
        seen = set()
        unique_txs = []
        for tx in sorted(txs, key=lambda x: x["time"], reverse=True):
            if tx["hash"] not in seen:
                seen.add(tx["hash"])
                unique_txs.append(tx)

        result["chains"]["BSC"]["txs"] = unique_txs
        result["chains"]["BSC"]["total_txs"] = len(unique_txs)
    else:
        print(f"[{wid}] BSCSCAN_API_KEY not set, skipping BSC")

    # ---- ETH ----
    if ETH_API_KEY:
        print(f"[{wid}] Fetching ETH txs for {addr[:10]}...")
        r1 = fetch_eth_txs(addr)
        if r1["error"]:
            print(f"[{wid}] ETH txlist error: {r1['error']}")
        r2 = fetch_eth_token_txs(addr)
        if r2["error"]:
            print(f"[{wid}] ETH tokentx error: {r2['error']}")

        txs = []
        for tx in r1.get("txs", []):
            txs.append(parse_eth_tx(tx, eth_price))
        for tx in r2.get("txs", []):
            txs.append(parse_eth_token_tx(tx, eth_price))

        seen = set()
        unique_txs = []
        for tx in sorted(txs, key=lambda x: x["time"], reverse=True):
            if tx["hash"] not in seen:
                seen.add(tx["hash"])
                unique_txs.append(tx)

        result["chains"]["ETH"]["txs"] = unique_txs
        result["chains"]["ETH"]["total_txs"] = len(unique_txs)
    else:
        print(f"[{wid}] ETHERSCAN_API_KEY not set, skipping ETH")

    return result


# ========== 主流程 ==========

def main():
    print("=" * 50)
    print("Dashboard Wallet Tracker")
    print(f"Time: {datetime.now().isoformat()}")
    print("=" * 50)

    # 获取 gas 价格
    print("Fetching gas prices...")
    bnb_price = fetch_crypto_price("binancecoin")
    eth_price = fetch_crypto_price("ethereum")
    print(f"BNB price: ${bnb_price}")
    print(f"ETH price: ${eth_price}")

    # 采集所有钱包
    wallets_data = {}
    for wallet in WALLETS:
        print(f"\nProcessing wallet: {wallet['id']}")
        data = fetch_wallet(wallet, bnb_price, eth_price)
        wallets_data[wallet["id"]] = data

    # 组装最终 JSON
    output = {
        "updated_at": datetime.now().isoformat(),
        "wallets": wallets_data,
    }

    # 原子写入：用 tmp 文件替换
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp_file = OUTPUT_FILE.with_suffix(".tmp")
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    tmp_file.replace(OUTPUT_FILE)

    print(f"\nDone. Written to {OUTPUT_FILE}")
    total_bsc = sum(w["chains"]["BSC"]["total_txs"] for w in wallets_data.values())
    total_eth = sum(w["chains"]["ETH"]["total_txs"] for w in wallets_data.values())
    print(f"Total BSC txs: {total_bsc}, ETH txs: {total_eth}")


if __name__ == "__main__":
    main()
