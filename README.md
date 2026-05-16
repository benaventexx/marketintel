# MarketIntel — AI-Powered Market Intelligence Platform

Full-stack market intelligence system with a React dashboard and Telegram bot, powered by FastAPI and Claude AI.

## Features

- **Live crypto prices** via CoinGecko (top 20 by market cap, 60s cache)
- **Portfolio tracking** with real-time P&L and AI analysis (buy/hold/sell)
- **Watchlist** with per-asset AI signals
- **Price alerts** checked every minute, notified via Telegram
- **Telegram bot** with 20+ commands — portfolio, prices, AI, notes, digests
- **JWT auth** with access + refresh tokens
- **Daily digest** sent at 08:00 UTC via Telegram

---

## Prerequisites

- Python 3.11+
- Node.js 18+
- Telegram bot token from [@BotFather](https://t.me/BotFather)
- Groq API key from [console.groq.com](https://console.groq.com) (free)

---

## Step 1 — Create the Telegram Bot

1. Open Telegram → search **@BotFather**
2. Send `/newbot`
3. Choose a name (e.g. `My Market Intel`)
4. Choose a username ending in `bot` (e.g. `mymarketintel_bot`)
5. Copy the token — you'll need it as `TELEGRAM_BOT_TOKEN`
6. Set your bot username as `VITE_BOT_USERNAME` in the frontend `.env`

---

## Local Development

### Backend

```bash
cd backend
cp .env.example .env
# Edit .env with your keys

pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

The API runs at http://localhost:8000  
Swagger docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
cp .env.example .env
# Set VITE_API_URL=http://localhost:8000
# Set VITE_BOT_USERNAME=your_bot_username

npm install
npm run dev
```

The dashboard runs at http://localhost:5173

---

## Deploy

### Backend → Render.com

1. Cria conta em [render.com](https://render.com)
2. New → Web Service → Connect GitHub → seleciona `marketintel`
3. Configurações:
   - **Root Directory:** `backend`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Adiciona as Environment Variables:
   ```
   GOOGLE_API_KEY=AIza...
   TELEGRAM_BOT_TOKEN=<do BotFather>
   JWT_SECRET=<string aleatória 64 chars>
   FRONTEND_URL=https://marketintel-app.web.app
   CORS_ORIGINS=https://marketintel-app.web.app
   ```
5. Deploy — o free tier chega para começar

### Frontend → Firebase Hosting

```bash
cd frontend

# Cria o .env com o URL do Render
echo "VITE_API_URL=https://your-service.onrender.com" > .env
echo "VITE_BOT_USERNAME=your_bot_username" >> .env

npm install
npm run build

npm install -g firebase-tools
firebase login
firebase init hosting
# → Use existing project → marketintel-app
# → Public directory: dist
# → Single-page app: yes
# → Overwrite index.html: no

firebase deploy
```

---

## Linking Telegram to Dashboard

1. Register/login at the dashboard
2. Go to **Settings** tab
3. Click **Generate Token** → copy the `/connect XXXXXX` command
4. Open your Telegram bot and send the command
5. Done — you'll receive price alerts and can use all bot commands

---

## Bot Commands Reference

| Command | Description |
|---------|-------------|
| `/start` | Welcome message |
| `/connect TOKEN` | Link dashboard account |
| `/help` | All commands |
| `/price BTC` | Price + AI signal |
| `/portfolio` | View portfolio P&L |
| `/add BTC 0.5 55000` | Add position |
| `/remove BTC` | Remove position |
| `/analyse` | Full AI portfolio analysis |
| `/watchlist` | View watchlist |
| `/watch SOL` | Add to watchlist |
| `/unwatch SOL` | Remove from watchlist |
| `/alert BTC above 70000` | Create price alert |
| `/alerts` | List active alerts |
| `/fear` | Fear & Greed Index |
| `/market` | Market overview |
| `/news` | AI-generated market news |
| `/digest` | Daily briefing |
| `/ask QUESTION` | Ask AI anything |
| `/note TEXT` | Save a market note |
| `/notes` | View recent notes |
| Any message | Treated as AI question |

---

## Architecture

```
marketintel/
├── backend/
│   ├── main.py          # FastAPI app + scheduler + bot lifecycle
│   ├── bot.py           # Telegram bot handlers
│   ├── database.py      # SQLAlchemy setup
│   ├── models.py        # User, Portfolio, Watchlist, PriceAlert, MarketNote
│   ├── auth.py          # JWT + bcrypt
│   ├── routes/          # API endpoints
│   │   ├── auth.py      # Register, login, refresh, telegram token
│   │   ├── portfolio.py # CRUD + AI analysis
│   │   ├── watchlist.py # CRUD + AI signals
│   │   ├── alerts.py    # CRUD (checking in scheduler)
│   │   └── market.py    # Prices, top coins, F&G, news, indices
│   └── services/
│       ├── crypto.py    # CoinGecko wrapper + 60s cache + fallback
│       ├── ai.py        # Groq API wrapper (llama-3.3-70b-versatile)
│       └── telegram_alerts.py # Send Telegram messages
└── frontend/
    └── src/
        ├── api/client.js      # Axios + JWT interceptors + refresh
        ├── store/auth.js      # Zustand auth state
        ├── pages/             # Login, Register, Dashboard
        └── components/        # Layout, Ticker, Portfolio, Watchlist,
                               # CryptoTable, Stocks, News, Signals,
                               # AIAdvisor, TelegramConnect, PriceAlerts
```

---

## Environment Variables

### Backend `.env`

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | SQLite or PostgreSQL URL |
| `JWT_SECRET` | Yes | Long random string for token signing |
| `GROQ_API_KEY` | Yes | From console.groq.com (free) |
| `TELEGRAM_BOT_TOKEN` | Yes | From @BotFather |
| `FRONTEND_URL` | Yes | For Telegram alert links |
| `CORS_ORIGINS` | Yes | Comma-separated allowed origins |

### Frontend `.env`

| Variable | Required | Description |
|----------|----------|-------------|
| `VITE_API_URL` | Yes | Backend URL |
| `VITE_BOT_USERNAME` | No | Telegram bot username (for UI display) |

---

## Migrating to PostgreSQL

Change `DATABASE_URL` to:
```
postgresql://user:password@host:5432/marketintel
```

Remove `connect_args` is handled automatically in `database.py`.
