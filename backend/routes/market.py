from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List
from database import get_db
import models
import auth as auth_utils
from services.crypto import get_market_data, get_fear_greed, get_top_coins
from services.ai import market_summary, answer_question

router = APIRouter(prefix="/market", tags=["market"])

STOCK_DATA = {
    "SP500": {"name": "S&P 500", "price": 5280.0, "change": 0.4},
    "NASDAQ": {"name": "NASDAQ", "price": 18420.0, "change": 0.6},
    "DAX": {"name": "DAX", "price": 18750.0, "change": 0.3},
    "GOLD": {"name": "Gold", "price": 2320.0, "change": -0.2},
}


@router.get("/prices")
async def get_prices(ids: str = Query(..., description="Comma-separated coin ids e.g. bitcoin,ethereum")):
    symbols = [s.strip() for s in ids.split(",")]
    data = await get_market_data(symbols)
    return data


@router.get("/fear-greed")
async def fear_greed_index():
    data = await get_fear_greed()
    return data


@router.get("/top")
async def top_coins():
    data = await get_top_coins(20)
    return data


@router.get("/news")
async def market_news(current_user: models.User = Depends(auth_utils.get_current_user)):
    from services.ai import generate_news
    news = await generate_news()
    return {"news": news}


@router.get("/indices")
def market_indices():
    import random
    result = {}
    for key, val in STOCK_DATA.items():
        noise = random.uniform(-0.3, 0.3)
        result[key] = {
            "name": val["name"],
            "price": round(val["price"] * (1 + noise / 100), 2),
            "change": round(val["change"] + noise, 2),
        }
    return result


@router.get("/analyse")
async def analyse_market(current_user: models.User = Depends(auth_utils.get_current_user)):
    top = await get_top_coins(10)
    fg = await get_fear_greed()
    analysis = await market_summary(top, fg)
    return {"analysis": analysis}
