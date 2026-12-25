# NSE Breakout Scanner

An automated web application that monitors all NSE-listed equity stocks, captures the 9:20–9:25 AM opening range, identifies breakouts and breakdowns every 5 minutes, saves daily data to Google Drive, and sends Telegram notifications.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Browser                              │
│           Next.js 14 Dashboard (port 3000)                  │
└─────────────────────┬───────────────────────────────────────┘
                      │ HTTP (proxied /api/*)
┌─────────────────────▼───────────────────────────────────────┐
│              FastAPI Backend (port 8000)                     │
│  ┌──────────────┐  ┌─────────────┐  ┌───────────────────┐  │
│  │  APScheduler │  │  SQLite DB  │  │  Fyers API v3     │  │
│  │  (5 jobs)    │  │             │  │  (market data)    │  │
│  └──────────────┘  └─────────────┘  └───────────────────┘  │
│  ┌──────────────┐  ┌─────────────┐  ┌───────────────────┐  │
│  │ Google Drive │  │  Telegram   │  │  Excel (openpyxl) │  │
│  │  API         │  │  Bot API    │  │                   │  │
│  └──────────────┘  └─────────────┘  └───────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

**Data flow:**
1. 8:00 AM – Download NSE equity list from Angel One master (2,000+ stocks)
2. 9:25 AM – Capture the 9:20–9:25 opening-range candle for every stock via Fyers API
3. Every 5 min (9:25–15:30) – Fetch latest completed 5-min candle, check close vs OR high/low, update DB, send Telegram for new signals
4. Every 5 min – Upload updated Excel to Google Drive
5. 3:35 PM – Finalize daily file, send market-close summary to Telegram

---

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- A **Fyers** trading account with API access ([myapi.fyers.in](https://myapi.fyers.in))
- A **Telegram Bot** token from [@BotFather](https://t.me/BotFather)
- A **Google Cloud** project with Drive API enabled (for Google Drive integration)

---

### 1. Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
copy .env.example .env     # Windows
cp .env.example .env       # macOS/Linux
```

Edit `backend/.env` and fill in your credentials:

```env
FYERS_CLIENT_ID=XXXX-100         # from myapi.fyers.in
FYERS_SECRET_KEY=your_secret
FYERS_REDIRECT_URI=http://localhost:8000/api/auth/fyers/callback
TELEGRAM_BOT_TOKEN=123456:ABC...
TELEGRAM_CHAT_ID=your_chat_id
```

Start the backend:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API is available at `http://localhost:8000`. Swagger docs at `http://localhost:8000/docs`.

---

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Dashboard available at `http://localhost:3000`.

---

### 3. First-Time Authentication

#### Fyers API (required for market data)

1. Open `http://localhost:3000/settings` → **Fyers API Setup**
2. Enter your Client ID and click **Connect Fyers**
3. Complete login on the Fyers website
4. The access token is saved automatically — it refreshes each day

Alternatively, use the API:
```
GET http://localhost:8000/api/auth/fyers/url
```
Open the returned URL in a browser, log in, and the callback stores the token.

#### Telegram Bot

1. Create a bot with [@BotFather](https://t.me/BotFather) → copy the token
2. Send `/start` to your bot, then get your chat ID from `https://api.telegram.org/bot<TOKEN>/getUpdates`
3. Enter both in `Settings → Telegram Setup`

#### Google Drive (optional)

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Enable the **Google Drive API**
3. Create OAuth 2.0 credentials → download as `credentials.json`
4. Place `credentials.json` in the `backend/` folder
5. Click **Connect Google Drive** in Settings — a browser window opens for authorization

---

### 4. Load Stock Universe

After Fyers authentication, trigger the initial stock list download:

```bash
curl -X POST http://localhost:8000/api/trigger/stock-universe
```

Or click the button in the dashboard. This downloads ~2,000 NSE equity stocks from the Angel One master file and stores them in the database.

---

## Scheduled Jobs

| Time (IST) | Job | Description |
|------------|-----|-------------|
| 8:00 AM | Stock Universe Refresh | Downloads latest NSE equity list |
| 9:25 AM | Opening Range Capture | Fetches 9:20–9:25 candle for all stocks |
| Every 5 min (9:25–15:30) | Stock Scanner | Checks breakout/breakdown, sends alerts |
| Every 5 min (9:25–15:30) | Google Drive Save | Uploads updated Excel snapshot |
| 3:35 PM | Market Close | Final file save + Telegram summary |

All jobs skip weekends and NSE trading holidays automatically.

---

## Manual Triggers (for testing)

```bash
# Reload stock universe
curl -X POST http://localhost:8000/api/trigger/stock-universe

# Capture opening range (use during 9:20-9:25 or for testing)
curl -X POST http://localhost:8000/api/trigger/opening-range

# Run one scan cycle
curl -X POST http://localhost:8000/api/trigger/scan
```

---

## Signal Logic

| Condition | Signal |
|-----------|--------|
| 5-min candle close > 9:20–9:25 High | 🟢 BUY |
| 5-min candle close < 9:20–9:25 Low | 🔴 SELL |
| Price between OR High and OR Low | ⚪ WAIT |

**Volume confirmation**: A signal is marked "confirmed" when the breakout candle's volume exceeds 1.5× the average of the previous 5 candles.

**Deduplication**: Telegram notifications are sent only once per symbol per signal type per day. Subsequent status changes (e.g., WAIT → BUY → SELL) each trigger one notification.

---

## Google Drive File Structure

```
Google Drive/
└── NSE STOCK MARKET DATA/
    ├── NSE_2026-01-02.xlsx
    ├── NSE_2026-01-03.xlsx
    └── NSE_2026-01-06.xlsx
```

Each Excel file has two sheets:

**Sheet 1 – Opening Range**

| Stock Name | Symbol | OR High | OR Low | Status | Signal Time | Signal Price |
|------------|--------|---------|--------|--------|-------------|--------------|

**Sheet 2 – Price History**

| Stock Name | Symbol | Time | Current Price | 5m High | 5m Low | Volume | Signal |
|------------|--------|------|---------------|---------|--------|--------|--------|

BUY rows are green, SELL rows are red, WAIT rows are grey.

---

## Telegram Notification Examples

**BUY Alert:**
```
🟢 NSE BREAKOUT ALERT

Stock: Reliance Industries
Symbol: RELIANCE
Opening Range High: ₹1,550.00
Current Price: ₹1,558.05
Breakout Time: 10:15
Breakout Difference: +0.52%
Signal: 🟢 BUY
📊 Volume Confirmed: Yes
```

**SELL Alert:**
```
🔴 NSE BREAKDOWN ALERT

Stock: Infosys
Symbol: INFY
Opening Range Low: ₹1,635.00
Current Price: ₹1,625.00
Breakdown Time: 10:30
Breakdown Difference: -0.61%
Signal: 🔴 SELL
📊 Volume Confirmed: No
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/stocks/summary` | Dashboard summary counts |
| GET | `/api/stocks` | All stocks with scanner data |
| GET | `/api/stocks?status=BUY` | Filter by signal |
| GET | `/api/stocks?search=reliance` | Search by name/symbol |
| GET | `/api/stocks/{symbol}` | Single stock detail |
| GET | `/api/signals/today` | Today's BUY/SELL signals |
| GET | `/api/signals/history?date=YYYY-MM-DD` | Historical signals |
| GET | `/api/settings` | Current settings |
| PUT | `/api/settings` | Update settings |
| GET | `/api/auth/fyers/url` | Fyers OAuth URL |
| GET | `/api/download/today` | Download today's Excel |
| GET | `/api/download/{date}` | Download specific day's Excel |
| POST | `/api/trigger/stock-universe` | Manual: reload stock list |
| POST | `/api/trigger/opening-range` | Manual: capture opening range |
| POST | `/api/trigger/scan` | Manual: run one scan |
| GET | `/health` | Health check |

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14, React 18, Tailwind CSS |
| Backend | Python 3.10+, FastAPI |
| Scheduler | APScheduler 3.10 |
| Database | SQLite (SQLAlchemy ORM) |
| Market Data | Fyers API v3 |
| Stock Universe | Angel One SmartAPI Master JSON |
| Excel Export | openpyxl |
| Cloud Storage | Google Drive API v3 |
| Notifications | Telegram Bot API |

---

## Project Structure

```
Stocks-breakout/
├── backend/
│   ├── main.py                   # FastAPI app
│   ├── config.py                 # Settings (pydantic-settings)
│   ├── database.py               # SQLAlchemy / SQLite
│   ├── models.py                 # ORM models
│   ├── schemas.py                # Pydantic response schemas
│   ├── requirements.txt
│   ├── .env.example
│   ├── routers/
│   │   ├── stocks.py             # /api/stocks/*
│   │   ├── signals.py            # /api/signals/*
│   │   ├── settings.py           # /api/settings, /api/auth/fyers/*
│   │   └── download.py           # /api/download/*
│   ├── services/
│   │   ├── market_data.py        # Fyers API integration
│   │   ├── stock_universe.py     # NSE stock list
│   │   ├── opening_range.py      # 9:20–9:25 candle capture
│   │   ├── scanner.py            # Breakout/breakdown logic
│   │   ├── scheduler.py          # APScheduler jobs
│   │   ├── excel_export.py       # Excel generation
│   │   ├── google_drive.py       # Drive upload/update
│   │   ├── telegram_notify.py    # Telegram alerts
│   │   └── holiday_calendar.py   # NSE holiday detection
│   └── utils/
│       ├── ist_time.py           # IST timezone helpers
│       └── retry.py              # Retry decorator
└── frontend/
    ├── src/
    │   ├── app/                  # Next.js App Router pages
    │   ├── components/           # React components
    │   ├── hooks/                # SWR data hooks
    │   ├── lib/                  # API client, TypeScript types
    │   └── utils/                # Formatters
    └── package.json
```

---

## Important Notes

1. **Fyers access token expires daily.** Re-authenticate at `/settings` each morning before 9:15 AM.
2. **API rate limits:** The scanner respects Fyers limits with 0.12s delays between history calls. With ~2,000 stocks and concurrency=10, one scan cycle takes approximately 25–30 seconds.
3. **Google Drive** integration is optional. The app works fully without it — daily Excel files can still be downloaded manually from `/api/download/today`.
4. **Telegram** is also optional. Disable notifications in Settings if not needed.
5. **Never commit** `.env`, `credentials.json`, or `token.json` to version control.
