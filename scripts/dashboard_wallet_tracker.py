# -*- coding: utf-8 -*-
"""
投资面板钱包链上数据采集器

用法:
  python scripts/dashboard_wallet_tracker.py
  python scripts/dashboard_wallet_tracker.py --wallet 0x...   # 单地址模式
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path("D:/project")
WALLETS_DATA_PATH = PROJECT_ROOT / "data" / "dashboard" / "wallets.json"


def load_wallets_data() -> dict:
    if not WALLETS_DATA_PATH.exists():
        return {"wallets": {}}
    with open(WALLETS_DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_wallets_data(data: dict) -> None:
    tmp = WALLETS_DATA_PATH.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    tmp.replace(WALLETS_DATA_PATH)


def fetch_wallet_onchain(wallet_id: str) -> dict:
    """采集单个钱包的链上数据（占位实现，可后续接入真实 API）"""
    # TODO: 接入真实链上数据 API（如 Etherscan、OKX 等）
    return {
        "balance": None,
        "last_updated": datetime.now().isoformat(),
        "status": "pending",
    }


def track_single_wallet(wallet_id: str) -> None:
    """单地址模式：只采集指定钱包"""
    data = load_wallets_data()
    wallets = data.get("wallets", {})

    if wallet_id not in wallets:
        wallets[wallet_id] = {}
    wallets[wallet_id]["last_refresh"] = datetime.now().isoformat()

    result = fetch_wallet_onchain(wallet_id)
    wallets[wallet_id].update(result)

    data["wallets"] = wallets
    data["updated_at"] = datetime.now().isoformat()
    save_wallets_data(data)
    print(f"钱包 {wallet_id} 采集完成")


def main() -> None:
    parser = argparse.ArgumentParser(description="钱包链上数据采集")
    parser.add_argument("--wallet", type=str, help="指定钱包地址（单地址模式）")
    args = parser.parse_args()

    if args.wallet:
        track_single_wallet(args.wallet)
    else:
        # 全量采集模式（暂无实现）
        print("用法: dashboard_wallet_tracker.py --wallet <wallet_id>")


if __name__ == "__main__":
    main()
