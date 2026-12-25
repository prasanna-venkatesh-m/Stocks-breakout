"""
NSE Stock Breakout & Breakdown Scanner – FastAPI application entry point.

Start the server:
    cd backend
    uvicorn main:app --reload --host 0.0.0.0 --port 8000
"""

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import init_db
from routers import download, scanner, signals, settings as settings_router, stocks
from services.scheduler import start_scheduler, stop_scheduler

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

# Silence noisy third-party loggers
logging.getLogger("apscheduler").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("googleapiclient").setLevel(logging.WARNING)


# ---------------------------------------------------------------------------
# Application lifespan
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown logic."""
    logger.info("=" * 60)
    logger.info("NSE Breakout Scanner starting up…")
    logger.info("=" * 60)

    # Create all DB tables
    init_db()

    # Seed DB-level settings from env if first run
    _seed_default_settings()

    # Start the background job scheduler
    await start_scheduler(app)

    logger.info("Application ready. Listening for requests.")
    yield

    # Shutdown
    logger.info("Application shutting down…")
    await stop_scheduler()
    logger.info("Shutdown complete.")


def _seed_default_settings() -> None:
    """
    Write env-level defaults into AppSettings if they don't already exist.
    This ensures the settings endpoint returns consistent values on first run.
    """
    from database import SessionLocal
    from models import AppSettings

    defaults = {
        "enable_buy_notifications": str(settings.ENABLE_BUY_NOTIFICATIONS),
        "enable_sell_notifications": str(settings.ENABLE_SELL_NOTIFICATIONS),
        "volume_multiplier": str(settings.VOLUME_CONFIRMATION_MULTIPLIER),
        "notification_threshold": str(settings.NOTIFICATION_THRESHOLD_PERCENT),
    }
    db = SessionLocal()
    try:
        for key, value in defaults.items():
            existing = db.query(AppSettings).filter(AppSettings.key == key).first()
            if not existing:
                db.add(AppSettings(key=key, value=value))
        db.commit()
    except Exception as exc:
        logger.warning("Could not seed default settings: %s", exc)
        db.rollback()
    finally:
        db.close()


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="NSE Breakout & Breakdown Scanner",
    description=(
        "Real-time NSE equity breakout/breakdown scanner using Fyers API. "
        "Monitors 2000+ NSE stocks based on 9:20–9:25 opening range every 5 minutes."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # Tighten to your frontend origin in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(stocks.router)
app.include_router(signals.router)
app.include_router(settings_router.router)
app.include_router(download.router)
app.include_router(scanner.router)


# ---------------------------------------------------------------------------
# Root / health endpoints
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Health"])
def health_check():
    """Service liveness probe."""
    return {"status": "ok", "service": "nse-breakout-scanner"}


@app.get("/", tags=["Health"])
def root():
    """Root endpoint – redirects callers to the API docs."""
    return {
        "message": "NSE Breakout & Breakdown Scanner API",
        "docs": "/docs",
        "health": "/health",
    }


# ---------------------------------------------------------------------------
# Manual trigger endpoints (useful for testing without waiting for the scheduler)
# ---------------------------------------------------------------------------

@app.post("/api/trigger/stock-universe", tags=["Manual Triggers"])
async def trigger_stock_universe_refresh():
    """Manually trigger an NSE stock universe refresh (downloads Angel One master)."""
    from database import SessionLocal
    from services.stock_universe import fetch_and_store_stock_universe

    db = SessionLocal()
    try:
        count = await fetch_and_store_stock_universe(db)
        return {"message": f"Stock universe refreshed: {count} active stocks.", "count": count}
    finally:
        db.close()


@app.post("/api/trigger/opening-range", tags=["Manual Triggers"])
async def trigger_opening_range_capture():
    """Manually trigger opening range capture (normally runs at 9:25 AM)."""
    if not settings.FYERS_ACCESS_TOKEN:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=400,
            detail="FYERS_ACCESS_TOKEN not set. Authenticate at /api/auth/fyers/url first.",
        )
    from database import SessionLocal
    from services.market_data import FyersDataService
    from services.opening_range import capture_opening_range

    fyers = FyersDataService(
        access_token=settings.FYERS_ACCESS_TOKEN,
        client_id=settings.FYERS_CLIENT_ID,
    )
    db = SessionLocal()
    try:
        count = await capture_opening_range(db, fyers)
        return {"message": f"Opening range captured for {count} stocks.", "count": count}
    finally:
        db.close()


@app.post("/api/trigger/scan", tags=["Manual Triggers"])
async def trigger_scan():
    """Manually trigger one scan cycle."""
    if not settings.FYERS_ACCESS_TOKEN:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=400,
            detail="FYERS_ACCESS_TOKEN not set. Authenticate at /api/auth/fyers/url first.",
        )
    from database import SessionLocal
    from services.market_data import FyersDataService
    from services.scanner import scan_all_stocks

    fyers = FyersDataService(
        access_token=settings.FYERS_ACCESS_TOKEN,
        client_id=settings.FYERS_CLIENT_ID,
    )
    db = SessionLocal()
    try:
        result = await scan_all_stocks(
            db, fyers,
            volume_multiplier=settings.VOLUME_CONFIRMATION_MULTIPLIER,
        )
        return {
            "message": "Scan complete.",
            "buy_count": len(result["buy"]),
            "sell_count": len(result["sell"]),
            "wait_count": len(result["wait"]),
            "new_signals": len(result["new_signals"]),
            "total_scanned": result["total_scanned"],
            "scan_time": result["scan_time"],
        }
    finally:
        db.close()
