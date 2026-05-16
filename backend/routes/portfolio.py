from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional
from database import get_db
import models
import auth as auth_utils
from services.crypto import get_market_data
from services.ai import analyse_portfolio

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


class PortfolioCreate(BaseModel):
    symbol: str
    quantity: float
    avg_price: float


class PortfolioUpdate(BaseModel):
    quantity: Optional[float] = None
    avg_price: Optional[float] = None


@router.get("")
async def list_portfolio(
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    positions = db.query(models.Portfolio).filter(models.Portfolio.user_id == current_user.id).all()
    if not positions:
        return []

    symbols = list({p.symbol.lower() for p in positions})
    market = await get_market_data(symbols)

    result = []
    for p in positions:
        md = market.get(p.symbol.lower(), {})
        current_price = md.get("price", p.avg_price)
        value = p.quantity * current_price
        cost = p.quantity * p.avg_price
        pnl = value - cost
        pnl_pct = ((current_price - p.avg_price) / p.avg_price * 100) if p.avg_price else 0
        result.append({
            "id": p.id,
            "symbol": p.symbol,
            "quantity": p.quantity,
            "avg_price": p.avg_price,
            "current_price": current_price,
            "value": value,
            "pnl": pnl,
            "pnl_pct": pnl_pct,
            "change_24h": md.get("change_24h", 0),
            "change_7d": md.get("change_7d", 0),
        })
    return result


@router.post("", status_code=201)
async def add_position(
    req: PortfolioCreate,
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.query(models.Portfolio).filter(
        models.Portfolio.user_id == current_user.id,
        models.Portfolio.symbol == req.symbol.upper(),
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Position already exists. Use PUT to update.")
    position = models.Portfolio(
        user_id=current_user.id,
        symbol=req.symbol.upper(),
        quantity=req.quantity,
        avg_price=req.avg_price,
    )
    db.add(position)
    db.commit()
    db.refresh(position)
    return {"id": position.id, "symbol": position.symbol, "quantity": position.quantity, "avg_price": position.avg_price}


@router.put("/{position_id}")
def update_position(
    position_id: int,
    req: PortfolioUpdate,
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    position = db.query(models.Portfolio).filter(
        models.Portfolio.id == position_id,
        models.Portfolio.user_id == current_user.id,
    ).first()
    if not position:
        raise HTTPException(status_code=404, detail="Position not found")
    if req.quantity is not None:
        position.quantity = req.quantity
    if req.avg_price is not None:
        position.avg_price = req.avg_price
    db.commit()
    db.refresh(position)
    return {"id": position.id, "symbol": position.symbol, "quantity": position.quantity, "avg_price": position.avg_price}


@router.delete("/{position_id}")
def delete_position(
    position_id: int,
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    position = db.query(models.Portfolio).filter(
        models.Portfolio.id == position_id,
        models.Portfolio.user_id == current_user.id,
    ).first()
    if not position:
        raise HTTPException(status_code=404, detail="Position not found")
    db.delete(position)
    db.commit()
    return {"detail": "Position removed"}


@router.get("/summary")
async def portfolio_summary(
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    positions = db.query(models.Portfolio).filter(models.Portfolio.user_id == current_user.id).all()
    if not positions:
        return {"total_value": 0, "total_pnl": 0, "total_pnl_pct": 0, "best": None, "worst": None}

    symbols = list({p.symbol.lower() for p in positions})
    market = await get_market_data(symbols)

    total_value = 0
    total_cost = 0
    enriched = []
    for p in positions:
        md = market.get(p.symbol.lower(), {})
        current_price = md.get("price", p.avg_price)
        value = p.quantity * current_price
        cost = p.quantity * p.avg_price
        pnl_pct = ((current_price - p.avg_price) / p.avg_price * 100) if p.avg_price else 0
        total_value += value
        total_cost += cost
        enriched.append({"symbol": p.symbol, "pnl_pct": pnl_pct, "value": value})

    enriched.sort(key=lambda x: x["pnl_pct"], reverse=True)
    total_pnl = total_value - total_cost
    total_pnl_pct = ((total_value - total_cost) / total_cost * 100) if total_cost else 0

    return {
        "total_value": total_value,
        "total_cost": total_cost,
        "total_pnl": total_pnl,
        "total_pnl_pct": total_pnl_pct,
        "best": enriched[0] if enriched else None,
        "worst": enriched[-1] if enriched else None,
        "positions_count": len(positions),
    }


@router.get("/analyse")
async def analyse_portfolio_route(
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    positions = db.query(models.Portfolio).filter(models.Portfolio.user_id == current_user.id).all()
    if not positions:
        raise HTTPException(status_code=400, detail="No positions in portfolio")

    symbols = list({p.symbol.lower() for p in positions})
    market = await get_market_data(symbols)

    positions_data = []
    for p in positions:
        md = market.get(p.symbol.lower(), {})
        current_price = md.get("price", p.avg_price)
        pnl_pct = ((current_price - p.avg_price) / p.avg_price * 100) if p.avg_price else 0
        positions_data.append({
            "symbol": p.symbol,
            "quantity": p.quantity,
            "avg_price": p.avg_price,
            "current_price": current_price,
            "pnl_pct": pnl_pct,
            "change_24h": md.get("change_24h", 0),
            "change_7d": md.get("change_7d", 0),
        })

    analysis = await analyse_portfolio(positions_data, market)
    return {"analysis": analysis}
