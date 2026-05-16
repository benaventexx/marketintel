import os
import logging
import httpx

logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")


async def send_message(chat_id: str, text: str) -> bool:
    if not BOT_TOKEN or not chat_id:
        return False
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
                json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
            )
            return resp.status_code == 200
    except Exception as e:
        logger.error(f"Telegram send error: {e}")
        return False


async def send_price_alert(chat_id: str, symbol: str, target_price: float, current_price: float, direction: str):
    direction_text = "above" if direction == "above" else "below"
    text = (
        f"🔔 <b>Price Alert Triggered!</b>\n\n"
        f"<b>{symbol}</b> is now {direction_text} your target\n"
        f"🎯 Target: <b>${target_price:,.2f}</b>\n"
        f"💰 Current: <b>${current_price:,.2f}</b>\n\n"
        f"📊 <a href='{FRONTEND_URL}'>Open Dashboard</a>"
    )
    return await send_message(chat_id, text)


async def send_daily_digest(chat_id: str, digest: str):
    text = f"📰 <b>Daily Market Digest</b>\n\n{digest}"
    return await send_message(chat_id, text)
