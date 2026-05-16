import asyncio
import logging
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.orm import Session

from database import engine, SessionLocal
import models
from routes import auth, portfolio, watchlist, alerts, market

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

models.Base.metadata.create_all(bind=engine)

limiter = Limiter(key_func=get_remote_address)
scheduler = AsyncIOScheduler()
bot_app = None


async def check_price_alerts():
    from services.crypto import get_price
    from services.telegram_alerts import send_price_alert

    db: Session = SessionLocal()
    try:
        active_alerts = db.query(models.PriceAlert).filter(models.PriceAlert.triggered == False).all()
        for alert in active_alerts:
            current_price = await get_price(alert.symbol)
            triggered = (
                (alert.direction == "above" and current_price >= alert.target_price) or
                (alert.direction == "below" and current_price <= alert.target_price)
            )
            if triggered:
                alert.triggered = True
                db.commit()
                user = db.query(models.User).filter(models.User.id == alert.user_id).first()
                if user and user.telegram_chat_id:
                    await send_price_alert(user.telegram_chat_id, alert.symbol, alert.target_price, current_price, alert.direction)
                    logger.info(f"Alert triggered: {alert.symbol} {alert.direction} ${alert.target_price}")
    except Exception as e:
        logger.error(f"Alert check error: {e}")
    finally:
        db.close()


async def send_daily_digests():
    from services.crypto import get_market_data, get_fear_greed
    from services.ai import daily_digest
    from services.telegram_alerts import send_daily_digest

    db: Session = SessionLocal()
    try:
        users = db.query(models.User).filter(models.User.telegram_chat_id.isnot(None)).all()
        fg = await get_fear_greed()
        for user in users:
            try:
                positions = db.query(models.Portfolio).filter(models.Portfolio.user_id == user.id).all()
                symbols = list({p.symbol.lower() for p in positions}) if positions else []
                market = await get_market_data(symbols) if symbols else {}
                portfolio_data = []
                for p in positions:
                    md = market.get(p.symbol.lower(), {})
                    price = md.get("price", p.avg_price)
                    pnl_pct = ((price - p.avg_price) / p.avg_price * 100) if p.avg_price else 0
                    portfolio_data.append({"symbol": p.symbol, "quantity": p.quantity, "pnl_pct": pnl_pct})
                digest = await daily_digest(portfolio_data, market, fg)
                await send_daily_digest(user.telegram_chat_id, digest)
            except Exception as e:
                logger.error(f"Digest error for user {user.id}: {e}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global bot_app
    scheduler.add_job(check_price_alerts, "interval", minutes=1, id="alert_check")
    scheduler.add_job(send_daily_digests, "cron", hour=8, minute=0, id="daily_digest")
    scheduler.start()
    logger.info("Scheduler started")

    if os.getenv("TELEGRAM_BOT_TOKEN"):
        try:
            from bot import create_application
            bot_app = create_application()
            await bot_app.initialize()
            await bot_app.start()
            await bot_app.updater.start_polling(drop_pending_updates=True)
            logger.info("Telegram bot started")
        except Exception as e:
            logger.error(f"Bot startup error: {e}")

    yield

    if bot_app:
        await bot_app.updater.stop()
        await bot_app.stop()
        await bot_app.shutdown()
    scheduler.shutdown()
    logger.info("Shutdown complete")


app = FastAPI(
    title="MarketIntel API",
    description="Market Intelligence Platform API",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(portfolio.router)
app.include_router(watchlist.router)
app.include_router(alerts.router)
app.include_router(market.router)


@app.get("/")
def root():
    return {"status": "ok", "service": "MarketIntel API"}


@app.get("/health")
def health():
    return {"status": "healthy"}
