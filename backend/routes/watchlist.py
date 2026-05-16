from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
import models
import auth as auth_utils
from services.crypto import get_market_data
from services.ai import analyse_asset, analyse_watchlist

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


class WatchlistAdd(BaseModel):
    symbol: str


@router.get("")
async def list_watchlist(
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    items = db.query(models.Watchlist).filter(models.Watchlist.user_id == current_user.id).all()
    if not items:
        return []

    symbols = [i.symbol.lower() for i in items]
    market = await get_market_data(symbols)

    result = []
    for item in items:
        md = market.get(item.symbol.lower(), {})
        signal_data = await analyse_asset(item.symbol, md.get("price", 0), md.get("change_24h", 0), md.get("change_7d", 0))
        result.append({
            "id": item.id,
            "symbol": item.symbol,
            "price": md.get("price", 0),
            "change_24h": md.get("change_24h", 0),
            "change_7d": md.get("change_7d", 0),
            "market_cap": md.get("market_cap", 0),
            "signal": signal_data.get("signal", "hold"),
            "reason": signal_data.get("reason", ""),
            "added_at": item.added_at,
        })
    return result


@router.post("", status_code=201)
def add_to_watchlist(
    req: WatchlistAdd,
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.query(models.Watchlist).filter(
        models.Watchlist.user_id == current_user.id,
        models.Watchlist.symbol == req.symbol.upper(),
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Symbol already in watchlist")
    item = models.Watchlist(user_id=current_user.id, symbol=req.symbol.upper())
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "symbol": item.symbol, "added_at": item.added_at}


@router.delete("/{symbol}")
def remove_from_watchlist(
    symbol: str,
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(models.Watchlist).filter(
        models.Watchlist.user_id == current_user.id,
        models.Watchlist.symbol == symbol.upper(),
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Symbol not in watchlist")
    db.delete(item)
    db.commit()
    return {"detail": f"{symbol.upper()} removed from watchlist"}


@router.get("/analyse")
async def analyse_watchlist_route(
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    items = db.query(models.Watchlist).filter(models.Watchlist.user_id == current_user.id).all()
    if not items:
        raise HTTPException(status_code=400, detail="Watchlist is empty")

    symbols = [i.symbol.lower() for i in items]
    market = await get_market_data(symbols)
    analysis = await analyse_watchlist([i.symbol for i in items], market)
    return {"analysis": analysis}
