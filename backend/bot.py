import os
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from sqlalchemy.orm import Session
from database import SessionLocal
import models
from services.crypto import get_price, get_market_data, get_fear_greed, get_top_coins
from services.ai import analyse_portfolio, analyse_asset, answer_question, daily_digest, generate_news

logger = logging.getLogger(__name__)
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")


def get_db() -> Session:
    return SessionLocal()


def get_user_by_chat(chat_id: str) -> models.User | None:
    db = get_db()
    try:
        return db.query(models.User).filter(models.User.telegram_chat_id == str(chat_id)).first()
    finally:
        db.close()


def require_linked(func):
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = get_user_by_chat(str(update.effective_chat.id))
        if not user:
            await update.message.reply_text(
                "❌ Account not linked.\n\n"
                f"1. Create an account at {FRONTEND_URL}\n"
                "2. Go to Settings → Telegram\n"
                "3. Generate a token and send /connect TOKEN here"
            )
            return
        await func(update, context, user)
    wrapper.__name__ = func.__name__
    return wrapper


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = get_user_by_chat(str(update.effective_chat.id))
    if user:
        await update.message.reply_text(
            f"👋 Welcome back, <b>{user.username}</b>!\n\n"
            "Your account is linked. Use /help to see all commands.",
            parse_mode="HTML"
        )
    else:
        await update.message.reply_text(
            "🚀 <b>Welcome to MarketIntel Bot!</b>\n\n"
            "Get real-time crypto prices, portfolio tracking, AI analysis and price alerts.\n\n"
            f"<b>Get started:</b>\n"
            f"1. Create account at {FRONTEND_URL}\n"
            f"2. Go to Settings → Telegram Connect\n"
            f"3. Generate token and send: /connect YOUR_TOKEN\n\n"
            "Use /help to see all commands.",
            parse_mode="HTML"
        )


async def cmd_connect(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /connect TOKEN\n\nGenerate a token in the dashboard under Settings.")
        return

    token = context.args[0].strip()
    chat_id = str(update.effective_chat.id)
    tg_username = update.effective_user.username or update.effective_user.first_name

    db = get_db()
    try:
        user = db.query(models.User).filter(models.User.telegram_token == token).first()
        if not user:
            await update.message.reply_text("❌ Invalid token. Generate a new one in the dashboard.")
            return
        user.telegram_chat_id = chat_id
        user.telegram_username = tg_username
        user.telegram_token = None
        db.commit()
        await update.message.reply_text(
            f"✅ <b>Account linked successfully!</b>\n\n"
            f"Hello, {user.username}! Your Telegram is now connected.\n"
            "Use /help to see all available commands.",
            parse_mode="HTML"
        )
    finally:
        db.close()


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📚 <b>MarketIntel Bot — Commands</b>\n\n"
        "<b>Setup</b>\n"
        "/start — Welcome message\n"
        "/connect TOKEN — Link your dashboard account\n\n"
        "<b>Prices & Market</b>\n"
        "/price SYMBOL — Price + AI signal (e.g. /price BTC)\n"
        "/market — Market overview\n"
        "/fear — Fear & Greed Index\n"
        "/news — AI-generated market news\n\n"
        "<b>Portfolio</b>\n"
        "/portfolio — View your portfolio\n"
        "/add SYM QTY PRICE — Add position (e.g. /add BTC 0.5 55000)\n"
        "/remove SYM — Remove position\n"
        "/analyse — Full AI portfolio analysis\n\n"
        "<b>Watchlist</b>\n"
        "/watchlist — View watchlist\n"
        "/watch SYM — Add to watchlist\n"
        "/unwatch SYM — Remove from watchlist\n\n"
        "<b>Alerts</b>\n"
        "/alert SYM above/below PRICE — Create price alert\n"
        "/alerts — List active alerts\n\n"
        "<b>Notes & AI</b>\n"
        "/note TEXT — Save a market note\n"
        "/notes — View recent notes\n"
        "/digest — Daily market digest\n"
        "/ask QUESTION — Ask the AI anything\n\n"
        "💬 Or just send any message to ask the AI!"
    )
    await update.message.reply_text(text, parse_mode="HTML")


@require_linked
async def cmd_price(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    if not context.args:
        await update.message.reply_text("Usage: /price SYMBOL (e.g. /price BTC)")
        return
    symbol = context.args[0].upper()
    await update.message.reply_text(f"⏳ Fetching {symbol} data...")
    data = await get_market_data([symbol.lower()])
    md = data.get(symbol.lower(), {})
    price = md.get("price", 0)
    c24 = md.get("change_24h", 0)
    c7 = md.get("change_7d", 0)
    signal_data = await analyse_asset(symbol, price, c24, c7)
    signal_emoji = {"buy": "🟢", "hold": "🟡", "sell": "🔴"}.get(signal_data.get("signal", "hold"), "🟡")
    text = (
        f"<b>{symbol}</b> — ${price:,.4f}\n\n"
        f"📈 24h: {c24:+.2f}%\n"
        f"📊 7d: {c7:+.2f}%\n"
        f"💰 Market Cap: ${md.get('market_cap', 0):,.0f}\n\n"
        f"{signal_emoji} <b>Signal: {signal_data.get('signal', 'hold').upper()}</b>\n"
        f"💬 {signal_data.get('reason', '')}"
    )
    await update.message.reply_text(text, parse_mode="HTML")


@require_linked
async def cmd_portfolio(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    db = get_db()
    try:
        positions = db.query(models.Portfolio).filter(models.Portfolio.user_id == user.id).all()
        if not positions:
            await update.message.reply_text("📂 Your portfolio is empty. Use /add SYM QTY PRICE to add positions.")
            return

        symbols = list({p.symbol.lower() for p in positions})
        market = await get_market_data(symbols)

        lines = ["<b>📊 Your Portfolio</b>\n"]
        total_value = 0
        total_cost = 0
        for p in positions:
            md = market.get(p.symbol.lower(), {})
            price = md.get("price", p.avg_price)
            value = p.quantity * price
            cost = p.quantity * p.avg_price
            pnl_pct = ((price - p.avg_price) / p.avg_price * 100) if p.avg_price else 0
            total_value += value
            total_cost += cost
            emoji = "🟢" if pnl_pct >= 0 else "🔴"
            lines.append(
                f"{emoji} <b>{p.symbol}</b>: {p.quantity} units\n"
                f"   Avg: ${p.avg_price:,.2f} | Now: ${price:,.2f}\n"
                f"   Value: ${value:,.2f} | P&L: {pnl_pct:+.1f}%"
            )

        total_pnl_pct = ((total_value - total_cost) / total_cost * 100) if total_cost else 0
        lines.append(f"\n💼 <b>Total: ${total_value:,.2f}</b> ({total_pnl_pct:+.1f}%)")
        await update.message.reply_text("\n".join(lines), parse_mode="HTML")
    finally:
        db.close()


@require_linked
async def cmd_add(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    if len(context.args) < 3:
        await update.message.reply_text("Usage: /add SYMBOL QUANTITY AVG_PRICE\nExample: /add BTC 0.5 55000")
        return
    try:
        symbol = context.args[0].upper()
        quantity = float(context.args[1])
        avg_price = float(context.args[2])
    except ValueError:
        await update.message.reply_text("❌ Invalid format. Example: /add BTC 0.5 55000")
        return

    db = get_db()
    try:
        existing = db.query(models.Portfolio).filter(
            models.Portfolio.user_id == user.id,
            models.Portfolio.symbol == symbol,
        ).first()
        if existing:
            await update.message.reply_text(f"⚠️ {symbol} already in portfolio. Use the dashboard to update it.")
            return
        pos = models.Portfolio(user_id=user.id, symbol=symbol, quantity=quantity, avg_price=avg_price)
        db.add(pos)
        db.commit()
        await update.message.reply_text(
            f"✅ Added <b>{quantity} {symbol}</b> @ ${avg_price:,.2f}\n"
            f"Total cost: ${quantity * avg_price:,.2f}",
            parse_mode="HTML"
        )
    finally:
        db.close()


@require_linked
async def cmd_remove(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    if not context.args:
        await update.message.reply_text("Usage: /remove SYMBOL")
        return
    symbol = context.args[0].upper()
    db = get_db()
    try:
        pos = db.query(models.Portfolio).filter(
            models.Portfolio.user_id == user.id,
            models.Portfolio.symbol == symbol,
        ).first()
        if not pos:
            await update.message.reply_text(f"❌ {symbol} not found in portfolio.")
            return
        db.delete(pos)
        db.commit()
        await update.message.reply_text(f"✅ Removed <b>{symbol}</b> from portfolio.", parse_mode="HTML")
    finally:
        db.close()


@require_linked
async def cmd_watchlist(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    db = get_db()
    try:
        items = db.query(models.Watchlist).filter(models.Watchlist.user_id == user.id).all()
        if not items:
            await update.message.reply_text("📋 Watchlist is empty. Use /watch SYMBOL to add.")
            return
        symbols = [i.symbol.lower() for i in items]
        market = await get_market_data(symbols)
        lines = ["<b>👁 Watchlist</b>\n"]
        for item in items:
            md = market.get(item.symbol.lower(), {})
            price = md.get("price", 0)
            c24 = md.get("change_24h", 0)
            emoji = "🟢" if c24 >= 0 else "🔴"
            lines.append(f"{emoji} <b>{item.symbol}</b>: ${price:,.4f} ({c24:+.1f}%)")
        await update.message.reply_text("\n".join(lines), parse_mode="HTML")
    finally:
        db.close()


@require_linked
async def cmd_watch(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    if not context.args:
        await update.message.reply_text("Usage: /watch SYMBOL")
        return
    symbol = context.args[0].upper()
    db = get_db()
    try:
        if db.query(models.Watchlist).filter(models.Watchlist.user_id == user.id, models.Watchlist.symbol == symbol).first():
            await update.message.reply_text(f"⚠️ {symbol} already in watchlist.")
            return
        db.add(models.Watchlist(user_id=user.id, symbol=symbol))
        db.commit()
        await update.message.reply_text(f"✅ <b>{symbol}</b> added to watchlist.", parse_mode="HTML")
    finally:
        db.close()


@require_linked
async def cmd_unwatch(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    if not context.args:
        await update.message.reply_text("Usage: /unwatch SYMBOL")
        return
    symbol = context.args[0].upper()
    db = get_db()
    try:
        item = db.query(models.Watchlist).filter(models.Watchlist.user_id == user.id, models.Watchlist.symbol == symbol).first()
        if not item:
            await update.message.reply_text(f"❌ {symbol} not in watchlist.")
            return
        db.delete(item)
        db.commit()
        await update.message.reply_text(f"✅ <b>{symbol}</b> removed from watchlist.", parse_mode="HTML")
    finally:
        db.close()


@require_linked
async def cmd_analyse(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    db = get_db()
    try:
        positions = db.query(models.Portfolio).filter(models.Portfolio.user_id == user.id).all()
        if not positions:
            await update.message.reply_text("📂 Portfolio is empty.")
            return
        await update.message.reply_text("🤖 Analysing portfolio... this may take a moment.")
        symbols = list({p.symbol.lower() for p in positions})
        market = await get_market_data(symbols)
        positions_data = []
        for p in positions:
            md = market.get(p.symbol.lower(), {})
            price = md.get("price", p.avg_price)
            pnl_pct = ((price - p.avg_price) / p.avg_price * 100) if p.avg_price else 0
            positions_data.append({
                "symbol": p.symbol, "quantity": p.quantity, "avg_price": p.avg_price,
                "current_price": price, "pnl_pct": pnl_pct,
                "change_24h": md.get("change_24h", 0), "change_7d": md.get("change_7d", 0),
            })
        analysis = await analyse_portfolio(positions_data, market)
        await update.message.reply_text(f"<b>🤖 Portfolio Analysis</b>\n\n{analysis}", parse_mode="HTML")
    finally:
        db.close()


@require_linked
async def cmd_fear(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    data = await get_fear_greed()
    value = data.get("value", 50)
    classification = data.get("classification", "Neutral")
    if value >= 75:
        emoji = "🤑"
        interpretation = "Extreme greed — market may be overextended. Consider taking profits."
    elif value >= 55:
        emoji = "😊"
        interpretation = "Greed — positive sentiment, but stay cautious."
    elif value >= 45:
        emoji = "😐"
        interpretation = "Neutral — no clear directional bias."
    elif value >= 25:
        emoji = "😟"
        interpretation = "Fear — potential buying opportunity for long-term investors."
    else:
        emoji = "😱"
        interpretation = "Extreme fear — historically a strong buy signal."

    await update.message.reply_text(
        f"{emoji} <b>Fear & Greed Index</b>\n\n"
        f"Value: <b>{value}/100</b> — {classification}\n\n"
        f"💬 {interpretation}",
        parse_mode="HTML"
    )


@require_linked
async def cmd_market(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    top = await get_top_coins(5)
    fg = await get_fear_greed()
    lines = [f"<b>🌍 Market Overview</b>\n", f"😨 Fear & Greed: <b>{fg.get('value', 50)}/100</b> ({fg.get('classification', 'Neutral')})\n"]
    for coin in top:
        c24 = coin.get("change_24h", 0)
        emoji = "🟢" if c24 >= 0 else "🔴"
        lines.append(f"{emoji} <b>{coin['symbol']}</b>: ${coin['price']:,.2f} ({c24:+.1f}%)")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


@require_linked
async def cmd_alert(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    if len(context.args) < 3:
        await update.message.reply_text("Usage: /alert SYMBOL above/below PRICE\nExample: /alert BTC above 70000")
        return
    try:
        symbol = context.args[0].upper()
        direction = context.args[1].lower()
        target_price = float(context.args[2])
    except (ValueError, IndexError):
        await update.message.reply_text("❌ Invalid format. Example: /alert BTC above 70000")
        return
    if direction not in ("above", "below"):
        await update.message.reply_text("❌ Direction must be 'above' or 'below'")
        return
    db = get_db()
    try:
        alert = models.PriceAlert(user_id=user.id, symbol=symbol, target_price=target_price, direction=direction)
        db.add(alert)
        db.commit()
        await update.message.reply_text(
            f"🔔 Alert set: <b>{symbol}</b> {direction} <b>${target_price:,.2f}</b>",
            parse_mode="HTML"
        )
    finally:
        db.close()


@require_linked
async def cmd_alerts(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    db = get_db()
    try:
        alerts = db.query(models.PriceAlert).filter(
            models.PriceAlert.user_id == user.id,
            models.PriceAlert.triggered == False,
        ).all()
        if not alerts:
            await update.message.reply_text("🔕 No active alerts.")
            return
        lines = ["<b>🔔 Active Alerts</b>\n"]
        for a in alerts:
            lines.append(f"• {a.symbol} {a.direction} ${a.target_price:,.2f}")
        await update.message.reply_text("\n".join(lines), parse_mode="HTML")
    finally:
        db.close()


@require_linked
async def cmd_news(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    await update.message.reply_text("📰 Generating market news...")
    news = await generate_news()
    lines = ["<b>📰 Market News</b>\n"]
    for item in news:
        sentiment_emoji = {"bullish": "🟢", "bearish": "🔴", "neutral": "🟡"}.get(item.get("sentiment", "neutral"), "🟡")
        lines.append(f"{sentiment_emoji} <b>{item['title']}</b>")
        lines.append(f"   {item.get('summary', '')} — <i>{item.get('source', '')} • {item.get('time', '')}</i>\n")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


@require_linked
async def cmd_digest(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    await update.message.reply_text("📊 Generating your daily digest...")
    db = get_db()
    try:
        positions = db.query(models.Portfolio).filter(models.Portfolio.user_id == user.id).all()
        symbols = list({p.symbol.lower() for p in positions}) if positions else []
        market = await get_market_data(symbols) if symbols else {}
        fg = await get_fear_greed()
        portfolio_data = []
        for p in positions:
            md = market.get(p.symbol.lower(), {})
            price = md.get("price", p.avg_price)
            pnl_pct = ((price - p.avg_price) / p.avg_price * 100) if p.avg_price else 0
            portfolio_data.append({"symbol": p.symbol, "quantity": p.quantity, "pnl_pct": pnl_pct})
        digest = await daily_digest(portfolio_data, market, fg)
        await update.message.reply_text(f"<b>📊 Daily Digest</b>\n\n{digest}", parse_mode="HTML")
    finally:
        db.close()


@require_linked
async def cmd_ask(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    if not context.args:
        await update.message.reply_text("Usage: /ask YOUR QUESTION\nExample: /ask Should I buy more ETH?")
        return
    question = " ".join(context.args)
    await update.message.reply_text("🤖 Thinking...")
    top = await get_top_coins(5)
    fg = await get_fear_greed()
    context_data = {"fear_greed": fg, "top_coins": top}
    answer = await answer_question(question, context_data)
    await update.message.reply_text(f"🤖 <b>AI Answer</b>\n\n{answer}", parse_mode="HTML")


@require_linked
async def cmd_note(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    if not context.args:
        await update.message.reply_text("Usage: /note YOUR NOTE TEXT")
        return
    content = " ".join(context.args)
    db = get_db()
    try:
        note = models.MarketNote(user_id=user.id, content=content)
        db.add(note)
        db.commit()
        await update.message.reply_text(f"📝 Note saved: {content}")
    finally:
        db.close()


@require_linked
async def cmd_notes(update: Update, context: ContextTypes.DEFAULT_TYPE, user: models.User):
    db = get_db()
    try:
        notes = db.query(models.MarketNote).filter(
            models.MarketNote.user_id == user.id
        ).order_by(models.MarketNote.created_at.desc()).limit(10).all()
        if not notes:
            await update.message.reply_text("📝 No notes yet. Use /note TEXT to add one.")
            return
        lines = ["<b>📝 Your Notes</b>\n"]
        for note in notes:
            lines.append(f"• {note.content}")
        await update.message.reply_text("\n".join(lines), parse_mode="HTML")
    finally:
        db.close()


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = get_user_by_chat(str(update.effective_chat.id))
    if not user:
        await update.message.reply_text(
            f"Please link your account first. Create one at {FRONTEND_URL} and use /connect TOKEN."
        )
        return
    question = update.message.text
    await update.message.reply_text("🤖 Thinking...")
    top = await get_top_coins(5)
    fg = await get_fear_greed()
    answer = await answer_question(question, {"fear_greed": fg, "top_coins": top})
    await update.message.reply_text(f"🤖 {answer}", parse_mode="HTML")


def create_application() -> Application:
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("connect", cmd_connect))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("price", cmd_price))
    app.add_handler(CommandHandler("portfolio", cmd_portfolio))
    app.add_handler(CommandHandler("add", cmd_add))
    app.add_handler(CommandHandler("remove", cmd_remove))
    app.add_handler(CommandHandler("watchlist", cmd_watchlist))
    app.add_handler(CommandHandler("watch", cmd_watch))
    app.add_handler(CommandHandler("unwatch", cmd_unwatch))
    app.add_handler(CommandHandler("analyse", cmd_analyse))
    app.add_handler(CommandHandler("fear", cmd_fear))
    app.add_handler(CommandHandler("market", cmd_market))
    app.add_handler(CommandHandler("alert", cmd_alert))
    app.add_handler(CommandHandler("alerts", cmd_alerts))
    app.add_handler(CommandHandler("news", cmd_news))
    app.add_handler(CommandHandler("digest", cmd_digest))
    app.add_handler(CommandHandler("ask", cmd_ask))
    app.add_handler(CommandHandler("note", cmd_note))
    app.add_handler(CommandHandler("notes", cmd_notes))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    return app
