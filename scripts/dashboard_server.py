# -*- coding: utf-8 -*-
"""
投资面板 FastAPI 后端

用法:
  python scripts/dashboard_server.py
  uvicorn dashboard_server:app --host 0.0.0.0 --port 8000
"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel

app = FastAPI(title="投资面板 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PROJECT_ROOT = Path("D:/project")
CONFIG_PATH = PROJECT_ROOT / "data" / "config" / "dashboard_assets.json"
SNAPSHOT_PATH = PROJECT_ROOT / "data" / "dashboard" / "snapshot.json"
TWITTER_PATH = PROJECT_ROOT / "data" / "dashboard" / "twitter_feed.json"
A_SHARE_NEWS_PATH = PROJECT_ROOT / "data" / "dashboard" / "a_share_news.json"
NEWS_SIGNALS_PATH = PROJECT_ROOT / "data" / "dashboard" / "news_signals.json"
EARNINGS_PATH = PROJECT_ROOT / "data" / "dashboard" / "earnings_dates.json"
EARNINGS_ANALYSIS_DIR = PROJECT_ROOT / "data" / "dashboard" / "earnings_analysis"
FRONTEND_PATH = PROJECT_ROOT / "docs" / "investment-dashboard.html"
DATA_DIR = PROJECT_ROOT / "data" / "dashboard"


def localize_name(name, lang: str = "zh"):
    """根据语言返回名称"""
    if isinstance(name, dict):
        return name.get(lang) or name.get("en") or name.get("zh") or ""
    return str(name) if name else ""


def localize_assets(data: dict, lang: str = "zh") -> dict:
    """把资产列表中的 name 字段本地化为字符串"""
    if not isinstance(data, dict) or "assets" not in data:
        return data
    for asset in data["assets"]:
        if "name" in asset:
            asset["name"] = localize_name(asset["name"], lang)
    return data


def load_dashboard_json(path: Path) -> dict:
    if not path.exists():
        return {"error": "文件不存在", "path": str(path)}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@app.get("/")
def root():
    if FRONTEND_PATH.exists():
        return FileResponse(str(FRONTEND_PATH))
    return {"message": "投资面板 API", "docs": "/docs"}


@app.get("/api/assets")
def get_assets(lang: str = Query("zh", description="语言: zh 或 en")):
    data = load_dashboard_json(CONFIG_PATH)
    return localize_assets(data, lang)


@app.get("/api/snapshot")
def get_snapshot(lang: str = Query("zh", description="语言: zh 或 en")):
    data = load_dashboard_json(SNAPSHOT_PATH)
    return localize_assets(data, lang)


@app.get("/api/twitter")
def get_twitter():
    return load_dashboard_json(TWITTER_PATH)


@app.get("/api/a_share_news")
def get_a_share_news():
    return load_dashboard_json(A_SHARE_NEWS_PATH)


@app.get("/api/news")
def get_news():
    return load_dashboard_json(NEWS_SIGNALS_PATH)


@app.get("/api/earnings")
def get_earnings():
    return load_dashboard_json(EARNINGS_PATH)


class AnalyzeEarningsBody(BaseModel):
    code: str


@app.post("/api/earnings/analyze")
def analyze_earnings(body: AnalyzeEarningsBody):
    """触发指定股票的最新财报分析（调用 dashboard_earnings_monitor.py --refresh-analysis）"""
    code = body.code.strip().upper()
    if not code:
        return JSONResponse(status_code=400, content={"error": "code 不能为空"})

    cmd = [
        sys.executable,
        str(PROJECT_ROOT / "scripts" / "dashboard_earnings_monitor.py"),
        "--refresh-analysis",
        code,
    ]
    try:
        subprocess.Popen(cmd, cwd=str(PROJECT_ROOT))
        return {"ok": True, "message": f"已触发 {code} 财报分析，请稍后刷新查看", "code": code}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"触发分析失败: {e}"})


@app.post("/api/refresh")
def refresh_data(
    type: str = Query("all", description="刷新类型: snapshot|twitter|news|all")
):
    valid_types = {"snapshot", "twitter", "news", "all", "price", "policy", "earnings"}
    if type not in valid_types:
        return JSONResponse(status_code=400, content={"error": f"无效类型: {type}"})

    scripts = {
        "snapshot": ["dashboard_data_collector.py"],
        "twitter": ["dashboard_twitter_collector.py"],
        "news": ["dashboard_a_share_news.py", "dashboard_news_analyzer.py", "dashboard_a_share_info_collector.py"],
        "price": ["dashboard_price_refresher.py"],
        "policy": ["dashboard_policy_macro_collector.py"],
        "earnings": ["dashboard_earnings_monitor.py"],
        "all": [
            "dashboard_data_collector.py",
            "dashboard_twitter_collector.py",
            "dashboard_a_share_news.py",
            "dashboard_a_share_info_collector.py",
            "dashboard_policy_macro_collector.py",
            "dashboard_news_analyzer.py",
            "dashboard_price_refresher.py",
            "dashboard_earnings_monitor.py",
        ],
    }

    triggered = []
    for script in scripts[type]:
        cmd = [sys.executable, str(PROJECT_ROOT / "scripts" / script)]
        subprocess.Popen(cmd, cwd=str(PROJECT_ROOT))
        triggered.append(script)

    return {"message": "已触发刷新", "type": type, "triggered": triggered}


class AddAssetBody(BaseModel):
    code: str
    market: str = "US"
    name: str | None = None
    sector: str | None = None
    tags: list[str] | None = None


def _save_dashboard_config(cfg: dict) -> None:
    """原子写回资产配置（UTF-8）"""
    tmp = CONFIG_PATH.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    tmp.replace(CONFIG_PATH)


@app.post("/api/watchlist/add")
def add_asset(body: AddAssetBody):
    """把股票加入自选配置，并触发快照采集；同时写入一个最小占位 snapshot 条目让前端立即显示"""
    code = body.code.strip().upper()
    if not code:
        return JSONResponse(status_code=400, content={"error": "code 不能为空"})

    market = "US" if body.market.strip().upper() in ("US", "美股") else "CN"

    try:
        cfg = load_dashboard_json(CONFIG_PATH)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"读取配置失败: {e}"})

    assets = cfg.get("assets", [])
    # 已存在检查（大小写不敏感）
    for a in assets:
        if str(a.get("code", "")).strip().upper() == code:
            return {
                "ok": False,
                "message": f"{code} 已在列表中",
                "code": code,
                "total": len(assets),
            }

    name = (body.name or "").strip()
    if not name:
        name = code
    asset = {
        "code": code,
        "name": {"zh": name, "en": name},
        "market": market,
        "type": "stock",
        "tags": (body.tags or ["watch"])[:3],
        "sector": (body.sector or "").strip() or "未分类",
        "sources": {"news": True} if market == "CN" else {"twitter": ["hanking66"]},
    }
    assets.append(asset)
    cfg["assets"] = assets
    cfg["updated_at"] = datetime.now().strftime("%Y-%m-%d")
    _save_dashboard_config(cfg)

    # 立即写入一个最小占位 snapshot 条目，让前端添加后能立刻显示
    placeholder = _build_snapshot_placeholder(asset)
    _append_snapshot_placeholder(placeholder)

    # 后台触发完整快照采集
    cmd = [sys.executable, str(PROJECT_ROOT / "scripts" / "dashboard_data_collector.py")]
    subprocess.Popen(cmd, cwd=str(PROJECT_ROOT))

    return {
        "ok": True,
        "message": f"已添加 {code}，正在刷新数据",
        "code": code,
        "market": market,
        "total": len(assets),
    }


def _build_snapshot_placeholder(asset: dict) -> dict:
    """为新添加资产构造最小占位快照条目"""
    code = asset["code"]
    market = asset.get("market", "US")
    # 尝试用实时价格模块获取一个价格
    price = None
    session = "unknown"
    source = "none"
    confidence = "unknown"
    if market == "US":
        try:
            sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
            import dashboard_price_fetcher as pf
            rt = pf.fetch_us_realtime([code])
            if code in rt and rt[code].get("price") is not None:
                d = rt[code]
                price = d.get("price")
                session = d.get("session", "unknown")
                source = d.get("source", "sina")
                confidence = d.get("confidence", "unknown")
        except Exception:
            pass
    return {
        "code": code,
        "name": asset.get("name", {}),
        "market": market,
        "type": asset.get("type", "stock"),
        "tags": asset.get("tags", []),
        "sector": asset.get("sector", ""),
        "price": price,
        "price_context": {
            "price": price,
            "session": session,
            "price_source": source,
            "price_confidence": confidence,
        },
        "fundamental": {},
        "technical": {},
        "meta": {"status": "pending", "error": "数据采集中，请稍后刷新"},
    }


def _append_snapshot_placeholder(placeholder: dict) -> None:
    """把占位条目追加到 snapshot.json（若不存在则追加）"""
    try:
        snapshot = {"assets": [], "generated_at": datetime.now().isoformat()}
        if SNAPSHOT_PATH.exists():
            with open(SNAPSHOT_PATH, "r", encoding="utf-8") as f:
                snapshot = json.load(f)
        assets = snapshot.get("assets", [])
        # 若已存在则替换
        codes = [a.get("code") for a in assets]
        if placeholder["code"] in codes:
            assets[codes.index(placeholder["code"])] = placeholder
        else:
            assets.append(placeholder)
        snapshot["assets"] = assets
        snapshot["generated_at"] = datetime.now().isoformat()
        with open(SNAPSHOT_PATH, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"写入 snapshot placeholder 失败: {e}", file=sys.stderr)



@app.get("/dashboard")
def serve_dashboard():
    if FRONTEND_PATH.exists():
        return FileResponse(str(FRONTEND_PATH))
    return {"error": "前端文件不存在"}


class RemoveAssetBody(BaseModel):
    code: str


@app.post("/api/watchlist/remove")
def remove_asset(body: RemoveAssetBody):
    """把股票从自选配置中移除"""
    code = body.code.strip().upper()
    if not code:
        return JSONResponse(status_code=400, content={"error": "code 不能为空"})

    try:
        cfg = load_dashboard_json(CONFIG_PATH)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"读取配置失败: {e}"})

    assets = cfg.get("assets", [])
    new_assets = [a for a in assets if str(a.get("code", "")).strip().upper() != code]
    removed = len(assets) - len(new_assets)

    if removed == 0:
        return {"ok": False, "message": f"{code} 不在列表中", "code": code, "total": len(assets)}

    cfg["assets"] = new_assets
    cfg["updated_at"] = datetime.now().strftime("%Y-%m-%d")
    _save_dashboard_config(cfg)

    return {"ok": True, "message": f"已删除 {code}", "code": code, "total": len(new_assets)}


@app.get("/api/policy_macro")
def api_policy_macro():
    path = DATA_DIR / "policy_macro.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"items": [], "generated_at": None}


@app.get("/api/earnings/analysis/{code}")
def get_earnings_analysis(code: str):
    path = EARNINGS_ANALYSIS_DIR / f"{code.upper()}.json"
    if not path.exists():
        return JSONResponse(status_code=404, content={"error": "分析不存在"})
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/a_share_info")
def api_a_share_info():
    path = DATA_DIR / "a_share_info.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"assets": {}, "generated_at": None}


@app.get("/api/ai_analysis/{code}")
def api_ai_analysis(code: str, force: bool = False):
    """获取个股 AI 深度分析（带缓存，force=true 强制刷新）。"""
    import dashboard_ai_analyzer as ai

    try:
        result = ai.analyze_code(code, use_cache=not force)
        return {"code": code, "analysis": result}
    except Exception as e:
        return {"code": code, "error": str(e)}


WALLETS_DATA_PATH = DATA_DIR / "wallets.json"


@app.get("/api/wallet/{wallet_id}")
def get_wallet(wallet_id: str):
    """返回指定钱包的链上数据"""
    if not WALLETS_DATA_PATH.exists():
        return {"error": "数据文件不存在"}
    with open(WALLETS_DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    wallet = data.get("wallets", {}).get(wallet_id)
    if not wallet:
        return {"error": f"钱包 {wallet_id} 不存在"}
    return {"wallet_id": wallet_id, **wallet}


@app.get("/api/wallet/{wallet_id}/refresh")
def refresh_wallet(wallet_id: str):
    """后台触发指定钱包的数据采集"""
    cmd = [sys.executable, str(PROJECT_ROOT / "scripts" / "dashboard_wallet_tracker.py"), "--wallet", wallet_id]
    subprocess.Popen(cmd, cwd=str(PROJECT_ROOT))
    return {"ok": True, "message": f"已开始采集 {wallet_id} 链上数据"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
