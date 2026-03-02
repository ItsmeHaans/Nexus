# backend/routes/invest.py
# ─────────────────────────────────────────────
#  NikiPanel — Investment Tracker Routes
#  Dependencies: httpx, sqlite (via database.py)
#
#  pip install httpx
#  (yfinance dihapus, diganti direct httpx ke Yahoo Finance + CoinGecko)
# ─────────────────────────────────────────────

import os
import json
import time
import asyncio
from datetime import datetime, timedelta
from typing import Optional

import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

router = APIRouter(prefix="/api/invest", tags=["invest"])

# ─────────────────────────────────────────────
# DATA FILE PATHS  (stored in backend/data/)
# ─────────────────────────────────────────────
DATA_DIR         = os.path.join(os.path.dirname(__file__), "..", "data")
PORTFOLIO_FILE   = os.path.join(DATA_DIR, "portfolio.json")
ALGO_NOTE_FILE   = os.path.join(DATA_DIR, "algo_note.json")

os.makedirs(DATA_DIR, exist_ok=True)

# ─────────────────────────────────────────────
# SIMPLE JSON STORE HELPERS
# ─────────────────────────────────────────────
def _load_json(path: str, default):
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return default

def _save_json(path: str, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ─────────────────────────────────────────────
# IN-MEMORY PRICE CACHE  (TTL: 60s)
# ─────────────────────────────────────────────
_price_cache: dict = {}
_CACHE_TTL = 60  # seconds

def _cache_get(key: str):
    entry = _price_cache.get(key)
    if entry and (time.time() - entry["ts"]) < _CACHE_TTL:
        return entry["data"]
    return None

def _cache_set(key: str, data):
    _price_cache[key] = {"ts": time.time(), "data": data}


# ─────────────────────────────────────────────
# COINGECKO TICKER MAP
# Crypto pakai CoinGecko ID
# ─────────────────────────────────────────────
COINGECKO_IDS = {
    "BTC":   "bitcoin",
    "ETH":   "ethereum",
    "BNB":   "binancecoin",
    "SOL":   "solana",
    "XRP":   "ripple",
    "ADA":   "cardano",
    "AVAX":  "avalanche-2",
    "DOT":   "polkadot",
    "DOGE":  "dogecoin",
    "MATIC": "matic-network",
    "LINK":  "chainlink",
    "UNI":   "uniswap",
    "PEPE":  "pepe",
    "SHIB":  "shiba-inu",
    "ONDO":  "ondo-finance",
    "RNDR":  "render-token",
    "LTC":   "litecoin",
    "ATOM":  "cosmos",
}

def is_crypto(ticker: str) -> bool:
    return ticker.upper() in COINGECKO_IDS


# ─────────────────────────────────────────────
# ── PRICE FETCH: CRYPTO via CoinGecko ────────
# ─────────────────────────────────────────────
async def _fetch_price_crypto(ticker: str) -> dict:
    cg_id = COINGECKO_IDS.get(ticker.upper())
    if not cg_id:
        return {"valid": False, "error": f"No CoinGecko ID for {ticker}"}

    url = (
        "https://api.coingecko.com/api/v3/simple/price"
        f"?ids={cg_id}&vs_currencies=usd&include_24hr_change=true&include_last_updated_at=true"
    )
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            r = await client.get(url)
            r.raise_for_status()
            d = r.json().get(cg_id, {})
            price      = d.get("usd")
            change_pct = d.get("usd_24h_change", 0.0)
            if price is None:
                raise ValueError("No price in response")
            return {
                "ticker":     ticker,
                "symbol":     cg_id,
                "price":      round(price, 6),
                "change_pct": round(change_pct or 0.0, 2),
                "name":       ticker,
                "valid":      True,
            }
    except Exception as e:
        return {"ticker": ticker, "price": None, "change_pct": 0.0, "name": ticker, "valid": False, "error": str(e)}


# ─────────────────────────────────────────────
# ── PRICE FETCH: SAHAM (US + IDX) via Yahoo ──
# Yahoo Finance direct httpx — no library needed
# IDX: ticker + ".JK"  (e.g. BBCA → BBCA.JK)
# US:  ticker as-is    (e.g. AAPL)
# ─────────────────────────────────────────────
def _resolve_yahoo_symbol(ticker: str) -> str:
    t = ticker.upper().strip()
    if t.endswith(".JK"):
        return t
    # Heuristic IDX: 4 huruf kapital tanpa titik → coba .JK
    # Tapi user bisa eksplisit pass "BBCA.JK" — lebih aman biarkan user tentukan
    return t

async def _fetch_price_stock(ticker: str) -> dict:
    symbol = _resolve_yahoo_symbol(ticker)
    url    = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=2d"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=10, headers=headers) as client:
            r = await client.get(url)
            r.raise_for_status()
            data = r.json()

        meta = data["chart"]["result"][0]["meta"]
        price      = meta.get("regularMarketPrice")
        prev_close = meta.get("chartPreviousClose") or meta.get("previousClose")
        name       = meta.get("shortName") or meta.get("longName") or ticker
        currency   = meta.get("currency", "USD")

        if price is None:
            raise ValueError("No regularMarketPrice")

        change_pct = ((price - prev_close) / prev_close * 100) if prev_close else 0.0

        return {
            "ticker":     ticker,
            "symbol":     symbol,
            "price":      round(price, 6),
            "change_pct": round(change_pct, 2),
            "name":       name,
            "currency":   currency,
            "valid":      True,
        }
    except Exception as e:
        return {"ticker": ticker, "symbol": symbol, "price": None, "change_pct": 0.0, "name": ticker, "valid": False, "error": str(e)}


# ─────────────────────────────────────────────
# ── UNIFIED PRICE FETCH (async) ──────────────
# Otomatis pilih CoinGecko (crypto) atau Yahoo (saham)
# ─────────────────────────────────────────────
async def fetch_price_data_async(ticker: str) -> dict:
    cached = _cache_get(f"price_{ticker}")
    if cached:
        return cached

    if is_crypto(ticker):
        result = await _fetch_price_crypto(ticker)
    else:
        result = await _fetch_price_stock(ticker)

    if result.get("valid"):
        _cache_set(f"price_{ticker}", result)
    return result


# Sync wrapper — untuk backward compat jika ada kode lama pakai run_in_executor
def fetch_price_data(ticker: str) -> dict:
    """Sync wrapper — dipakai oleh run_in_executor di summary endpoint."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Kalau dipanggil dari dalam async context, buat task baru
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, fetch_price_data_async(ticker))
                return future.result()
        return loop.run_until_complete(fetch_price_data_async(ticker))
    except Exception as e:
        return {"ticker": ticker, "price": None, "change_pct": 0.0, "name": ticker, "valid": False, "error": str(e)}


# ─────────────────────────────────────────────
# ── CANDLES: Yahoo Finance intraday 5m ───────
# (tetap pakai Yahoo, sama seperti sebelumnya tapi tanpa yfinance library)
# ─────────────────────────────────────────────
async def fetch_candles_1d_async(ticker: str) -> list:
    cached = _cache_get(f"candles_{ticker}")
    if cached is not None:
        return cached

    # Crypto pakai CoinGecko market chart, saham pakai Yahoo
    if is_crypto(ticker):
        candles = await _fetch_candles_crypto(ticker)
    else:
        candles = await _fetch_candles_stock(ticker)

    _cache_set(f"candles_{ticker}", candles)
    return candles


async def _fetch_candles_crypto(ticker: str) -> list:
    cg_id = COINGECKO_IDS.get(ticker.upper())
    if not cg_id:
        return []
    url = f"https://api.coingecko.com/api/v3/coins/{cg_id}/market_chart?vs_currency=usd&days=1&interval=hourly"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url)
            r.raise_for_status()
            prices = r.json().get("prices", [])
            return [{"time": int(p[0] / 1000), "value": round(p[1], 6)} for p in prices]
    except Exception:
        return []


async def _fetch_candles_stock(ticker: str) -> list:
    symbol = _resolve_yahoo_symbol(ticker)
    url    = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=5m&range=1d"
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=10, headers=headers) as client:
            r = await client.get(url)
            r.raise_for_status()
            data    = r.json()
            result  = data["chart"]["result"][0]
            timestamps = result.get("timestamp", [])
            closes     = result["indicators"]["quote"][0].get("close", [])
            candles = []
            for ts, c in zip(timestamps, closes):
                if c is not None:
                    candles.append({"time": int(ts), "value": round(c, 6)})
            return candles
    except Exception:
        return []


def fetch_candles_1d(ticker: str) -> list:
    """Sync wrapper untuk backward compat."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, fetch_candles_1d_async(ticker))
                return future.result()
        return loop.run_until_complete(fetch_candles_1d_async(ticker))
    except Exception:
        return []


# ─────────────────────────────────────────────
# HELPERS: BTC Dominance (CoinGecko)
# ─────────────────────────────────────────────
async def fetch_btc_dominance() -> float:
    cached = _cache_get("btc_dominance")
    if cached is not None:
        return cached

    try:
        async with httpx.AsyncClient(timeout=8) as client:
            r = await client.get("https://api.coingecko.com/api/v3/global")
            r.raise_for_status()
            d = r.json()
            val = d["data"]["market_cap_percentage"].get("btc", 0.0)
            val = round(val, 2)
            _cache_set("btc_dominance", val)
            return val
    except Exception:
        return 0.0


# ─────────────────────────────────────────────
# HELPERS: Fear & Greed (alternative.me)
# ─────────────────────────────────────────────
async def fetch_fear_greed() -> dict:
    cached = _cache_get("fear_greed")
    if cached is not None:
        return cached

    try:
        async with httpx.AsyncClient(timeout=8) as client:
            r = await client.get("https://api.alternative.me/fng/?limit=1")
            r.raise_for_status()
            d = r.json()
            entry = d["data"][0]
            result = {
                "value": int(entry["value"]),
                "label": entry["value_classification"].upper(),
            }
            _cache_set("fear_greed", result)
            return result
    except Exception:
        return {"value": 0, "label": "UNKNOWN"}


# ─────────────────────────────────────────────
# HELPERS: News (NewsAPI + CryptoPanic)
# ─────────────────────────────────────────────
NEWS_API_KEY     = os.getenv("NEWS_API_KEY", "")
CRYPTOPANIC_KEY  = os.getenv("CRYPTOPANIC_KEY", "")

async def fetch_news() -> list:
    cached = _cache_get("news")
    if cached is not None:
        return cached

    articles = []
    tasks = []

    async with httpx.AsyncClient(timeout=10) as client:

        # ── NewsAPI (US finance + general) ──
        if NEWS_API_KEY:
            tasks.append(_fetch_newsapi(client))

        # ── CryptoPanic (crypto news) ──
        if CRYPTOPANIC_KEY:
            tasks.append(_fetch_cryptopanic(client))
        else:
            # Fallback: CryptoPanic public (no key, limited)
            tasks.append(_fetch_cryptopanic_public(client))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        for r in results:
            if isinstance(r, list):
                articles.extend(r)

    # Sort by date descending, deduplicate by title
    seen = set()
    unique = []
    for a in sorted(articles, key=lambda x: x.get("publishedAt",""), reverse=True):
        if a["title"] not in seen:
            seen.add(a["title"])
            unique.append(a)

    result = unique[:30]
    _cache_set("news", result)
    return result


async def _fetch_newsapi(client: httpx.AsyncClient) -> list:
    try:
        r = await client.get(
            "https://newsapi.org/v2/top-headlines",
            params={
                "apiKey": NEWS_API_KEY,
                "category": "business",
                "language": "en",
                "pageSize": 15,
            }
        )
        r.raise_for_status()
        d = r.json()
        return [
            {
                "title":       a.get("title",""),
                "url":         a.get("url","#"),
                "source":      a.get("source",{}).get("name","NewsAPI"),
                "publishedAt": a.get("publishedAt",""),
            }
            for a in d.get("articles",[])
            if a.get("title") and "[Removed]" not in a.get("title","")
        ]
    except Exception:
        return []


async def _fetch_cryptopanic(client: httpx.AsyncClient) -> list:
    try:
        r = await client.get(
            "https://cryptopanic.com/api/v1/posts/",
            params={
                "auth_token": CRYPTOPANIC_KEY,
                "public": "true",
                "kind": "news",
                "filter": "hot",
            }
        )
        r.raise_for_status()
        d = r.json()
        return [
            {
                "title":       a.get("title",""),
                "url":         a.get("url","#"),
                "source":      a.get("source",{}).get("title","CryptoPanic"),
                "publishedAt": a.get("published_at",""),
            }
            for a in d.get("results",[])
        ]
    except Exception:
        return []


async def _fetch_cryptopanic_public(client: httpx.AsyncClient) -> list:
    """No-key fallback — CryptoPanic RSS-like endpoint."""
    try:
        r = await client.get(
            "https://cryptopanic.com/api/v1/posts/",
            params={"public": "true", "kind": "news"},
        )
        r.raise_for_status()
        d = r.json()
        return [
            {
                "title":       a.get("title",""),
                "url":         a.get("url","#"),
                "source":      a.get("source",{}).get("title","Crypto"),
                "publishedAt": a.get("published_at",""),
            }
            for a in d.get("results",[])[:15]
        ]
    except Exception:
        return []


# ─────────────────────────────────────────────
# PYDANTIC MODELS
# ─────────────────────────────────────────────
class PortfolioItem(BaseModel):
    ticker: str
    name:   Optional[str] = ""
    weight: Optional[float] = 0.0

class PortfolioPayload(BaseModel):
    items: list[PortfolioItem]

class AlgoNotePayload(BaseModel):
    note: str


# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────

@router.get("/summary")
async def get_invest_summary():
    """
    Main dashboard summary — fetches everything in parallel:
      - portfolio prices
      - chart candles for top 2 tickers
      - news
      - btc dominance
      - fear & greed
      - algo note
    """
    portfolio_raw = _load_json(PORTFOLIO_FILE, {"items": []})["items"]
    algo_note_raw = _load_json(ALGO_NOTE_FILE, {"note": ""})["note"]

    # Fetch prices for portfolio items
    async def _get_price(item):
        data = await fetch_price_data_async(item["ticker"])
        return {**item, **data}

    portfolio_tasks = [_get_price(item) for item in portfolio_raw]

    # Chart tickers = top 2 portfolio items (or fallback)
    chart_tickers = [item["ticker"] for item in portfolio_raw[:2]] or ["BTC", "AAPL"]

    async def _get_chart(ticker):
        price_data  = await fetch_price_data_async(ticker)
        candle_data = await fetch_candles_1d_async(ticker)
        logo = f"../assets/images/{ticker.lower()}logo.png"
        return {
            "ticker":     ticker,
            "price":      price_data.get("price"),
            "change_pct": price_data.get("change_pct", 0),
            "candles":    candle_data,
            "logo":       logo,
        }

    # Run all async in parallel
    results = await asyncio.gather(
        asyncio.gather(*portfolio_tasks),
        asyncio.gather(*[_get_chart(t) for t in chart_tickers]),
        fetch_news(),
        fetch_btc_dominance(),
        fetch_fear_greed(),
        return_exceptions=True
    )

    portfolio_filled, charts, news, btc_dom, fng = [
        r if not isinstance(r, Exception) else []
        for r in results
    ]

    # Handle scalar exceptions
    if isinstance(btc_dom, Exception): btc_dom = 0.0
    if isinstance(fng, Exception): fng = {"value": 0, "label": "UNKNOWN"}

    return {
        "portfolio":      portfolio_filled,
        "charts":         charts,
        "news":           news,
        "btc_dominance":  btc_dom,
        "fear_greed":     fng,
        "algo_note":      algo_note_raw,
    }


@router.get("/validate-ticker")
async def validate_ticker(symbol: str = Query(..., min_length=1, max_length=20)):
    """
    Validate a ticker symbol by fetching its price.
    Returns {valid: bool, name: str, message: str}
    """
    ticker = symbol.upper().strip()
    data   = await fetch_price_data_async(ticker)

    if data["valid"] and data["price"] is not None:
        return {"valid": True, "name": data["name"], "price": data["price"]}
    else:
        return {
            "valid": False,
            "message": f"'{ticker}' not found. Check ticker spelling (e.g. BTC, AAPL, BBCA.JK)",
        }


@router.put("/portfolio")
async def update_portfolio(payload: PortfolioPayload):
    """Save portfolio items (max 6)."""
    items = [item.dict() for item in payload.items[:6]]
    _save_json(PORTFOLIO_FILE, {"items": items})

    # Invalidate price cache for changed tickers
    for item in items:
        _price_cache.pop(f"price_{item['ticker']}", None)
        _price_cache.pop(f"candles_{item['ticker']}", None)

    return {"success": True, "count": len(items)}


@router.get("/portfolio")
async def get_portfolio():
    """Get current portfolio."""
    data = _load_json(PORTFOLIO_FILE, {"items": []})
    return data


@router.put("/algo-note")
async def update_algo_note(payload: AlgoNotePayload):
    """Save trading algorithm note (max 200 chars)."""
    note = payload.note.strip()[:200]
    _save_json(ALGO_NOTE_FILE, {"note": note})
    return {"success": True}


@router.get("/algo-note")
async def get_algo_note():
    return _load_json(ALGO_NOTE_FILE, {"note": ""})


@router.get("/prices")
async def get_prices(tickers: str = Query(...)):
    """
    Batch price fetch. tickers = comma-separated, e.g. "BTC,AAPL,BBCA.JK"
    """
    ticker_list = [t.strip().upper() for t in tickers.split(",") if t.strip()]
    results = await asyncio.gather(*[
        fetch_price_data_async(t)
        for t in ticker_list[:10]  # max 10
    ])
    return {"prices": results}