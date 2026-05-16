import httpx
import asyncio
import time
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

_cache: Dict[str, dict] = {}
_cache_ts: Dict[str, float] = {}
CACHE_TTL = 60

COINGECKO_BASE = "https://api.coingecko.com/api/v3"

SYMBOL_TO_ID = {
    "btc": "bitcoin", "eth": "ethereum", "sol": "solana", "bnb": "binancecoin",
    "ada": "cardano", "xrp": "ripple", "dot": "polkadot", "doge": "dogecoin",
    "avax": "avalanche-2", "matic": "matic-network", "link": "chainlink",
    "uni": "uniswap", "atom": "cosmos", "ltc": "litecoin", "algo": "algorand",
    "bitcoin": "bitcoin", "ethereum": "ethereum", "solana": "solana",
}

FALLBACK_PRICES = {
    "bitcoin": {"price": 67000, "change_24h": 1.2, "change_7d": 3.4, "market_cap": 1320000000000},
    "ethereum": {"price": 3500, "change_24h": 0.8, "change_7d": 2.1, "market_cap": 420000000000},
    "solana": {"price": 180, "change_24h": 2.4, "change_7d": 8.7, "market_cap": 82000000000},
    "binancecoin": {"price": 580, "change_24h": 0.5, "change_7d": 1.2, "market_cap": 86000000000},
    "ripple": {"price": 0.62, "change_24h": -0.3, "change_7d": -1.5, "market_cap": 34000000000},
    "cardano": {"price": 0.48, "change_24h": 1.1, "change_7d": 3.2, "market_cap": 17000000000},
    "dogecoin": {"price": 0.15, "change_24h": 3.2, "change_7d": 12.4, "market_cap": 21000000000},
    "polkadot": {"price": 7.8, "change_24h": 1.8, "change_7d": 4.1, "market_cap": 11000000000},
    "chainlink": {"price": 15.2, "change_24h": 2.1, "change_7d": 6.3, "market_cap": 9000000000},
    "avalanche-2": {"price": 38, "change_24h": 1.5, "change_7d": 5.8, "market_cap": 15000000000},
}


def _normalize_symbol(symbol: str) -> str:
    s = symbol.lower()
    return SYMBOL_TO_ID.get(s, s)


def _is_cached(key: str) -> bool:
    return key in _cache and (time.time() - _cache_ts.get(key, 0)) < CACHE_TTL


async def get_market_data(symbols: List[str]) -> Dict[str, dict]:
    ids = [_normalize_symbol(s) for s in symbols]
    ids_str = ",".join(set(ids))
    cache_key = "market_" + ids_str

    if _is_cached(cache_key):
        return _cache[cache_key]

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{COINGECKO_BASE}/coins/markets",
                params={
                    "vs_currency": "usd",
                    "ids": ids_str,
                    "order": "market_cap_desc",
                    "sparkline": False,
                    "price_change_percentage": "24h,7d",
                },
            )
            resp.raise_for_status()
            data = resp.json()

        result = {}
        for coin in data:
            result[coin["id"]] = {
                "price": coin.get("current_price", 0),
                "change_24h": coin.get("price_change_percentage_24h", 0),
                "change_7d": coin.get("price_change_percentage_7d_in_currency", 0),
                "market_cap": coin.get("market_cap", 0),
                "volume": coin.get("total_volume", 0),
                "name": coin.get("name", ""),
                "image": coin.get("image", ""),
                "symbol": coin.get("symbol", "").upper(),
            }

        for sym, cg_id in zip(symbols, ids):
            if cg_id in result:
                result[sym.lower()] = result[cg_id]

        _cache[cache_key] = result
        _cache_ts[cache_key] = time.time()
        return result

    except Exception as e:
        logger.warning(f"CoinGecko API error: {e} — using fallback data")
        result = {}
        for sym, cg_id in zip(symbols, ids):
            fallback = FALLBACK_PRICES.get(cg_id, {"price": 0, "change_24h": 0, "change_7d": 0, "market_cap": 0})
            result[sym.lower()] = fallback
            result[cg_id] = fallback
        return result


async def get_price(symbol: str) -> float:
    data = await get_market_data([symbol])
    cg_id = _normalize_symbol(symbol)
    return data.get(cg_id, data.get(symbol.lower(), {})).get("price", 0)


async def get_top_coins(limit: int = 20) -> List[dict]:
    cache_key = f"top_{limit}"
    if _is_cached(cache_key):
        return _cache[cache_key]

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{COINGECKO_BASE}/coins/markets",
                params={
                    "vs_currency": "usd",
                    "order": "market_cap_desc",
                    "per_page": limit,
                    "page": 1,
                    "sparkline": False,
                    "price_change_percentage": "24h,7d",
                },
            )
            resp.raise_for_status()
            data = resp.json()

        result = [
            {
                "rank": i + 1,
                "id": c["id"],
                "symbol": c["symbol"].upper(),
                "name": c["name"],
                "price": c.get("current_price", 0),
                "change_24h": c.get("price_change_percentage_24h", 0),
                "change_7d": c.get("price_change_percentage_7d_in_currency", 0),
                "market_cap": c.get("market_cap", 0),
                "volume": c.get("total_volume", 0),
                "image": c.get("image", ""),
            }
            for i, c in enumerate(data)
        ]
        _cache[cache_key] = result
        _cache_ts[cache_key] = time.time()
        return result

    except Exception as e:
        logger.warning(f"CoinGecko top coins error: {e}")
        return list(FALLBACK_PRICES.items())[:limit]


async def get_fear_greed() -> dict:
    cache_key = "fear_greed"
    if _is_cached(cache_key):
        return _cache[cache_key]

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get("https://api.alternative.me/fng/")
            resp.raise_for_status()
            data = resp.json()
            item = data["data"][0]
            result = {
                "value": int(item["value"]),
                "classification": item["value_classification"],
                "timestamp": item["timestamp"],
            }
        _cache[cache_key] = result
        _cache_ts[cache_key] = time.time()
        return result
    except Exception as e:
        logger.warning(f"Fear & Greed API error: {e}")
        return {"value": 55, "classification": "Greed", "timestamp": str(int(time.time()))}
