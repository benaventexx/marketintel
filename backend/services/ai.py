import os
import json
import logging
import google.generativeai as genai

logger = logging.getLogger(__name__)

MODEL = "gemini-2.5-flash"
_configured = False


def _configure():
    global _configured
    if not _configured:
        genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
        _configured = True


async def _call(prompt: str, system: str = "You are a professional financial markets analyst.") -> str:
    try:
        _configure()
        model = genai.GenerativeModel(
            model_name=MODEL,
            system_instruction=system,
        )
        full_prompt = prompt
        response = await model.generate_content_async(
            full_prompt,
            generation_config=genai.GenerationConfig(max_output_tokens=1024, temperature=0.7),
        )
        return response.text
    except Exception as e:
        logger.error(f"Gemini API error: {e}")
        return f"AI analysis unavailable. Error: {str(e)}"


async def analyse_portfolio(positions: list, market_data: dict) -> str:
    positions_text = "\n".join(
        f"- {p['symbol']}: {p['quantity']} units @ ${p['avg_price']:,.2f} avg | "
        f"Current: ${p['current_price']:,.2f} | P&L: {p['pnl_pct']:+.1f}% | 24h: {p['change_24h']:+.1f}%"
        for p in positions
    )
    prompt = f"""Analyse this crypto portfolio and give clear buy/sell/hold recommendations.

Portfolio:
{positions_text}

For each position provide:
1. Signal: BUY / HOLD / SELL
2. Reasoning (2-3 sentences)
3. Risk level: Low/Medium/High

End with a brief overall portfolio assessment and diversification advice.
Be direct and actionable."""
    return await _call(prompt)


async def analyse_watchlist(symbols: list, market_data: dict) -> str:
    symbols_text = "\n".join(
        f"- {s}: ${market_data.get(s.lower(), {}).get('price', 0):,.4f} | "
        f"24h: {market_data.get(s.lower(), {}).get('change_24h', 0):+.1f}% | "
        f"7d: {market_data.get(s.lower(), {}).get('change_7d', 0):+.1f}%"
        for s in symbols
    )
    prompt = f"""Analyse these watchlist assets and give entry signals.

Assets:
{symbols_text}

For each asset: Signal (BUY/WAIT/AVOID), target entry price range, brief justification (1-2 sentences).
Be concise and direct."""
    return await _call(prompt)


async def analyse_asset(symbol: str, price: float, change_24h: float, change_7d: float) -> dict:
    prompt = f"""Analyse {symbol} at ${price:,.4f} (24h: {change_24h:+.1f}%, 7d: {change_7d:+.1f}%).

Return a JSON object with exactly these two keys:
- "signal": one of "buy", "hold", "sell"
- "reason": one sentence explanation

Return ONLY valid JSON. No markdown, no extra text."""

    text = await _call(prompt, system="You are a crypto analyst. Return only valid JSON objects.")
    try:
        text = text.strip()
        if "```" in text:
            parts = text.split("```")
            text = parts[1] if len(parts) > 1 else text
            if text.startswith("json"):
                text = text[4:]
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            text = text[start:end]
        return json.loads(text)
    except Exception:
        signal = "hold"
        if change_24h > 3:
            signal = "buy"
        elif change_24h < -3:
            signal = "sell"
        return {"signal": signal, "reason": f"{symbol} showing {change_24h:+.1f}% in 24h."}


async def market_summary(top_coins: list, fear_greed: dict) -> str:
    coins_text = "\n".join(
        f"#{c.get('rank', i+1)} {c.get('name', c.get('id', '?'))}: "
        f"${c.get('price', 0):,.2f} ({c.get('change_24h', 0):+.1f}%)"
        for i, c in enumerate(top_coins[:10])
    )
    fg_val = fear_greed.get("value", 50)
    fg_class = fear_greed.get("classification", "Neutral")

    prompt = f"""Write a concise market summary.

Fear & Greed: {fg_val}/100 ({fg_class})

Top 10 Crypto:
{coins_text}

Write 3 paragraphs:
1. Overall market sentiment and trend
2. Key movers and notable patterns
3. What to watch this week

Be analytical and actionable. Under 250 words."""
    return await _call(prompt)


async def generate_news() -> list:
    prompt = """Generate 5 realistic crypto/financial market news headlines for today.

Return a JSON array. Each object must have exactly these keys:
- "title": headline string
- "summary": 1-2 sentence summary string
- "sentiment": one of "bullish", "bearish", "neutral"
- "source": realistic news source name string
- "time": time string like "2h ago"

Return ONLY a valid JSON array. No markdown, no extra text."""

    text = await _call(prompt, system="You are a financial news generator. Return only valid JSON arrays.")
    try:
        text = text.strip()
        if "```" in text:
            parts = text.split("```")
            text = parts[1] if len(parts) > 1 else text
            if text.startswith("json"):
                text = text[4:]
        start = text.find("[")
        end = text.rfind("]") + 1
        if start != -1 and end > start:
            text = text[start:end]
        return json.loads(text)
    except Exception:
        return [
            {"title": "Bitcoin holds above $65K as institutional demand rises", "summary": "Major institutions continue accumulating BTC.", "sentiment": "bullish", "source": "CoinDesk", "time": "2h ago"},
            {"title": "Ethereum network upgrades boost developer activity", "summary": "New tooling attracts developers to the ecosystem.", "sentiment": "bullish", "source": "The Block", "time": "4h ago"},
            {"title": "Fed signals potential rate cut in Q3", "summary": "Markets rally on dovish Fed commentary.", "sentiment": "bullish", "source": "Bloomberg Crypto", "time": "6h ago"},
        ]


async def answer_question(question: str, market_context: dict) -> str:
    context_text = json.dumps(market_context, indent=2)
    prompt = f"""Current market context:
{context_text}

User question: {question}

Give a clear, helpful answer using the market context. Be direct and practical. Max 300 words."""
    return await _call(prompt)


async def daily_digest(user_portfolio: list, market_data: dict, fear_greed: dict) -> str:
    portfolio_text = "\n".join(
        f"- {p['symbol']}: {p['quantity']} units | P&L: {p.get('pnl_pct', 0):+.1f}%"
        for p in user_portfolio
    ) if user_portfolio else "No positions"

    fg_val = fear_greed.get("value", 50)
    fg_class = fear_greed.get("classification", "Neutral")

    prompt = f"""Write a daily market digest.

Fear & Greed: {fg_val}/100 ({fg_class})

User Portfolio:
{portfolio_text}

Write a concise briefing covering:
1. Market mood in one sentence
2. Portfolio highlights (if any)
3. Key opportunities to watch today
4. One risk to be aware of

Under 200 words. Direct and useful."""
    return await _call(prompt)
