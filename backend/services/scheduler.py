"""
APScheduler-based job scheduler for the NSE scanner.

All jobs run in IST and are gated by is_today_trading_day() so they silently
skip weekends and NSE holidays.
"""

import logging
from datetime import datetime
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import FastAPI

from config import settings
from database import SessionLocal
from services.holiday_calendar import is_today_trading_day
from utils.ist_time import now_ist, today_ist

logger = logging.getLogger(__name__)

_scheduler: Optional[AsyncIOScheduler] = None

IST_ZONE = "Asia/Kolkata"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_fyers_service():
    """Build a FyersDataService from current settings. Returns None if not configured."""
    if not settings.FYERS_ACCESS_TOKEN or not settings.FYERS_CLIENT_ID:
        logger.warning("Fyers credentials not set – scanner jobs will be skipped.")
        return None
    from services.market_data import FyersDataService
    return FyersDataService(
        access_token=settings.FYERS_ACCESS_TOKEN,
        client_id=settings.FYERS_CLIENT_ID,
    )


def _get_drive_service():
    """Build a GoogleDriveService. Returns None if credentials file is missing."""
    import os
    if not os.path.exists(settings.GOOGLE_CREDENTIALS_PATH):
        return None
    try:
        from services.google_drive import GoogleDriveService
        return GoogleDriveService(
            credentials_path=settings.GOOGLE_CREDENTIALS_PATH,
            token_path=settings.GOOGLE_TOKEN_PATH,
        )
    except Exception as exc:
        logger.warning("Could not initialise GoogleDriveService: %s", exc)
        return None


def _get_notifier():
    """Build a TelegramNotifier from current settings."""
    from services.telegram_notify import TelegramNotifier
    return TelegramNotifier(
        bot_token=settings.TELEGRAM_BOT_TOKEN,
        chat_id=settings.TELEGRAM_CHAT_ID,
    )


# ---------------------------------------------------------------------------
# Job definitions
# ---------------------------------------------------------------------------

async def _fetch_stock_universe_job():
    """8:00 AM – refresh the NSE stock universe from Angel One master."""
    if not is_today_trading_day():
        logger.info("Stock universe refresh skipped (non-trading day).")
        return
    logger.info("Job: fetch_stock_universe started.")
    from services.stock_universe import fetch_and_store_stock_universe
    db = SessionLocal()
    try:
        count = await fetch_and_store_stock_universe(db)
        logger.info("Stock universe refreshed: %d active stocks.", count)
    except Exception as exc:
        logger.error("fetch_stock_universe_job error: %s", exc)
    finally:
        db.close()


async def _capture_opening_range_job():
    """9:25 AM – capture the 9:20–9:25 opening range candle for all stocks."""
    if not is_today_trading_day():
        logger.info("Opening range capture skipped (non-trading day).")
        return
    logger.info("Job: capture_opening_range started.")
    fyers = _get_fyers_service()
    if fyers is None:
        return
    db = SessionLocal()
    try:
        from services.opening_range import capture_opening_range
        count = await capture_opening_range(db, fyers)
        logger.info("Opening range captured for %d stocks.", count)

        # Notify market open on Telegram
        notifier = _get_notifier()
        await notifier.send_market_open(count)
    except Exception as exc:
        logger.error("capture_opening_range_job error: %s", exc)
    finally:
        db.close()


async def _scan_stocks_job():
    """Every 5 min 9:25–15:30 – run the breakout/breakdown scanner."""
    if not is_today_trading_day():
        return
    now = now_ist()
    # Only run during monitoring window
    start_h, start_m = 9, 25
    end_h, end_m = 15, 30
    if not (
        (now.hour > start_h or (now.hour == start_h and now.minute >= start_m))
        and (now.hour < end_h or (now.hour == end_h and now.minute <= end_m))
    ):
        return

    logger.info("Job: scan_stocks at %s", now.strftime("%H:%M"))
    fyers = _get_fyers_service()
    if fyers is None:
        return

    db = SessionLocal()
    try:
        from services.scanner import scan_all_stocks, already_notified, log_notification
        result = await scan_all_stocks(
            db, fyers, volume_multiplier=settings.VOLUME_CONFIRMATION_MULTIPLIER
        )

        # Send Telegram notifications for new signals
        notifier = _get_notifier()
        date = today_ist()
        for signal in result.get("new_signals", []):
            sym = signal["symbol"]
            sig_type = signal["status"]   # BUY or SELL

            # Dedup check
            if already_notified(db, sym, sig_type, date):
                continue

            # Apply threshold filter
            threshold = settings.NOTIFICATION_THRESHOLD_PERCENT
            if sig_type == "BUY":
                pct = abs(signal.get("pct_from_high", 0))
            else:
                pct = abs(signal.get("pct_from_low", 0))

            if pct < threshold:
                logger.debug(
                    "Signal %s %s filtered out (pct=%.2f < threshold=%.2f)",
                    sym, sig_type, pct, threshold,
                )
                continue

            sent = False
            if sig_type == "BUY" and settings.ENABLE_BUY_NOTIFICATIONS:
                sent = await notifier.send_buy_alert(
                    symbol=sym,
                    name=signal["name"],
                    or_high=signal["or_high"],
                    current_price=signal["current_price"],
                    signal_time=signal.get("signal_time", ""),
                    volume_confirmed=signal.get("vol_confirmed", False),
                )
            elif sig_type == "SELL" and settings.ENABLE_SELL_NOTIFICATIONS:
                sent = await notifier.send_sell_alert(
                    symbol=sym,
                    name=signal["name"],
                    or_low=signal["or_low"],
                    current_price=signal["current_price"],
                    signal_time=signal.get("signal_time", ""),
                    volume_confirmed=signal.get("vol_confirmed", False),
                )

            if sent:
                msg_preview = f"{sig_type} signal for {sym} at {signal['current_price']}"
                log_notification(db, sym, sig_type, msg_preview)

    except Exception as exc:
        logger.error("scan_stocks_job error: %s", exc)
    finally:
        db.close()


async def _save_to_drive_job():
    """Every 5 min during market hours – save Excel snapshot to Google Drive."""
    if not is_today_trading_day():
        return
    drive = _get_drive_service()
    if drive is None:
        return
    logger.debug("Job: save_to_drive started.")
    db = SessionLocal()
    try:
        url = drive.save_daily_file(db)
        logger.debug("Drive file updated: %s", url)
    except Exception as exc:
        logger.warning("save_to_drive_job error: %s", exc)
    finally:
        db.close()


async def _market_close_job():
    """3:35 PM – finalise the daily Excel and send end-of-day Telegram summary."""
    if not is_today_trading_day():
        return
    logger.info("Job: market_close_job running.")
    db = SessionLocal()
    try:
        from models import OpeningRange
        date = today_ist()
        buy_count = db.query(OpeningRange).filter(
            OpeningRange.date == date, OpeningRange.status == "BUY"
        ).count()
        sell_count = db.query(OpeningRange).filter(
            OpeningRange.date == date, OpeningRange.status == "SELL"
        ).count()
        total = db.query(OpeningRange).filter(OpeningRange.date == date).count()

        notifier = _get_notifier()
        await notifier.send_market_close(buy_count, sell_count, total)

        # Final Drive upload
        drive = _get_drive_service()
        if drive:
            url = drive.save_daily_file(db)
            logger.info("Market close – final file saved: %s", url)
    except Exception as exc:
        logger.error("market_close_job error: %s", exc)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Scheduler lifecycle
# ---------------------------------------------------------------------------

async def start_scheduler(app: FastAPI) -> None:
    """
    Initialise and start the APScheduler AsyncIOScheduler.
    Called from the FastAPI lifespan context manager.
    """
    global _scheduler
    _scheduler = AsyncIOScheduler(timezone=IST_ZONE)

    # 8:00 AM – stock universe refresh (Monday to Friday only via is_today_trading_day check)
    _scheduler.add_job(
        _fetch_stock_universe_job,
        CronTrigger(hour=8, minute=0, timezone=IST_ZONE),
        id="fetch_stock_universe",
        name="Fetch NSE Stock Universe",
        max_instances=1,
        coalesce=True,
    )

    # 9:25 AM – capture opening ranges
    _scheduler.add_job(
        _capture_opening_range_job,
        CronTrigger(hour=9, minute=25, timezone=IST_ZONE),
        id="capture_opening_range",
        name="Capture Opening Range",
        max_instances=1,
        coalesce=True,
    )

    # Every 5 minutes 9:25–15:30 – scan for breakouts
    _scheduler.add_job(
        _scan_stocks_job,
        CronTrigger(
            hour="9-15",
            minute="25,30,35,40,45,50,55,0,5,10,15,20",
            timezone=IST_ZONE,
        ),
        id="scan_stocks",
        name="Scan Stocks for Breakout/Breakdown",
        max_instances=1,
        coalesce=True,
    )

    # Every 5 minutes during market hours – save to Drive
    _scheduler.add_job(
        _save_to_drive_job,
        CronTrigger(
            hour="9-15",
            minute="25,30,35,40,45,50,55,0,5,10,15,20",
            timezone=IST_ZONE,
        ),
        id="save_to_drive",
        name="Save Daily File to Google Drive",
        max_instances=1,
        coalesce=True,
    )

    # 3:35 PM – market close finalisation
    _scheduler.add_job(
        _market_close_job,
        CronTrigger(hour=15, minute=35, timezone=IST_ZONE),
        id="market_close",
        name="Market Close Finalisation",
        max_instances=1,
        coalesce=True,
    )

    _scheduler.start()
    logger.info("APScheduler started with %d jobs.", len(_scheduler.get_jobs()))

    # On startup: check if we should reload today's opening range
    await _on_startup_recovery()


async def _on_startup_recovery():
    """
    If the app restarts during market hours and opening range data already
    exists for today, log it and continue scanning from where we left off.
    """
    from services.opening_range import has_opening_range_data
    db = SessionLocal()
    try:
        if has_opening_range_data(db):
            logger.info(
                "Startup recovery: opening range data for %s already exists – "
                "continuing from current state.",
                today_ist(),
            )
        else:
            logger.info("Startup recovery: no opening range data for today yet.")
    except Exception as exc:
        logger.error("Startup recovery check failed: %s", exc)
    finally:
        db.close()


async def stop_scheduler() -> None:
    """Gracefully shut down the scheduler. Called from lifespan cleanup."""
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("APScheduler stopped.")
    _scheduler = None


def get_scheduler() -> Optional[AsyncIOScheduler]:
    """Return the running scheduler instance (or None)."""
    return _scheduler
