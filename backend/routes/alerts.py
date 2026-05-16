from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db
import models
import auth as auth_utils

router = APIRouter(prefix="/alerts", tags=["alerts"])


class AlertCreate(BaseModel):
    symbol: str
    target_price: float
    direction: str  # "above" or "below"


@router.get("")
def list_alerts(
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    alerts = db.query(models.PriceAlert).filter(
        models.PriceAlert.user_id == current_user.id,
    ).all()
    return [
        {
            "id": a.id,
            "symbol": a.symbol,
            "target_price": a.target_price,
            "direction": a.direction,
            "triggered": a.triggered,
            "created_at": a.created_at,
        }
        for a in alerts
    ]


@router.post("", status_code=201)
def create_alert(
    req: AlertCreate,
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    if req.direction not in ("above", "below"):
        raise HTTPException(status_code=400, detail="direction must be 'above' or 'below'")
    alert = models.PriceAlert(
        user_id=current_user.id,
        symbol=req.symbol.upper(),
        target_price=req.target_price,
        direction=req.direction,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return {
        "id": alert.id,
        "symbol": alert.symbol,
        "target_price": alert.target_price,
        "direction": alert.direction,
        "triggered": alert.triggered,
        "created_at": alert.created_at,
    }


@router.delete("/{alert_id}")
def delete_alert(
    alert_id: int,
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    alert = db.query(models.PriceAlert).filter(
        models.PriceAlert.id == alert_id,
        models.PriceAlert.user_id == current_user.id,
    ).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    db.delete(alert)
    db.commit()
    return {"detail": "Alert removed"}
