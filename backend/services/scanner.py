"""
Core breakout / breakdown scanner.

Runs every 5 minutes during market hours (9:25–15:30 IST).
For each stock that has an opening range for today, it fetches the latest
completed 5-minute candle, checks for breakout or breakdown, updates the DB,
and returns new signal information for notification dispatch.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from models import NotificationLog, OpeningRange, PriceHistory, Stock
from services.market_data import FyersDataService
from utils.ist_time import now_ist, today_ist

logger = logging.getLogger(__name__)

_CONCURRENCY = 10
_INTER_REQUEST_DELAY = 0.12   # seconds between individual Fyers calls


# ---------------------------------------------------------------------------
# Pure logic helpers (stateless, easy to unit-test)
# ---------------------------------------------------------------------------

def check_breakout(
    candle_close: float,
    or_high: float,
    or_low: float,
    current_status: str,
) -> str:
    """
    Determine the new signal status based on the latest candle close vs the
    opening range boundaries.

    Returns "BUY", "SELL", or "WAIT".
    Once a stock has broken out / broken down, the status is sticky for the day
    (we don't flip from BUY → SELL intraday; that would require a separate rule).
    """
    if candle_close > or_high:
        return "BUY"
    if candle_close < or_low:
        return "SELL"
    return "WAIT"


def calculate_pct_diff(price: float, reference: float) -> float:
    """Return the percentage difference of price from reference, rounded to 2dp."""
    if reference == 0:
        return 0.0
    return round(((price - reference) / reference) * 100, 2)


def _average_volume(price_histories: List[PriceHistory], n: int = 5) -> float:
    """Return average volume of the last n price history entries."""
    recent = price_histories[-n:] if len(price_histories) >= n else price_histories
    if not recent:
        return 0.0
    return sum(r.volume for r in recent) / len(recent)


def is_volume_confirmed(
    candle_volume: float,
    db: Session,
    symbol: str,
    date: str,
    multiplier: float = 1.5,
) -> bool:
    """
    Return True if the candle volume exceeds `multiplier` × average of the
    previous 5 candles' volumes for this symbol today.
    """
    histories = (
        db.query(PriceHistory)
        .filter(PriceHistory.symbol == symbol, PriceHistory.date == date)
        .order_by(PriceHistory.id.desc())
        .limit(5)
        .all()
    )
    avg = _average_volume(histories)
    if avg == 0:
        return True   # no prior data → accept as confirmed
    return candle_volume >= avg * multiplier


# ---------------------------------------------------------------------------
# Per-stock scan
# ---------------------------------------------------------------------------

async def _scan_one_stock(
    or_record: OpeningRange,
    fyers_service: FyersDataService,
    db: Session,
    semaphore: asyncio.Semaphore,
    volume_multiplier: float,
) -> Optional[dict]:
    """
    Fetch the latest completed 5-min candle for one stock, persist the price
    history entry, evaluate breakout/breakdown, and return a result dict.
    Returns None if data could not be fetched.
    """
    async with semaphore:
        await asyncio.sleep(_INTER_REQUEST_DELAY)
        try:
            candle = await fyers_service.get_latest_completed_candle(or_record.symbol)
        except Exception as exc:
            logger.error("Candle fetch failed for %s: %s", or_record.symbol, exc)
            return None

    if candle is None:
        return None

    date = today_ist()
    new_status = check_breakout(
        candle["close"], or_record.high, or_record.low, or_record.status
    )
    vol_confirmed = is_volume_confirmed(
        candle["volume"], db, or_record.symbol, date, volume_multiplier
    )

    # Persist price history
    history_entry = PriceHistory(
        date=date,
        stock_id=or_record.stock_id,
        symbol=or_record.symbol,
        timestamp=str(candle["timestamp"]),
        current_price=candle["close"],
        candle_high=candle["high"],
        candle_low=candle["low"],
        volume=candle["volume"],
        signal=new_status,
    )
    db.add(history_entry)

    previous_status = or_record.status
    is_new_signal = (new_status != "WAIT") and (previous_status != new_status)

    # Update opening range record when status changes
    if new_status != previous_status:
        or_record.status = new_status
        if new_status != "WAIT":
            now = now_ist()
            or_record.signal_time = now.strftime("%H:%M")
            or_record.signal_price = candle["close"]

    return {
        "symbol": or_record.symbol,
        "name": or_record.name,
        "or_high": or_record.high,
        "or_low": or_record.low,
        "current_price": candle["close"],
        "candle_volume": candle["volume"],
        "status": new_status,
        "previous_status": previous_status,
        "is_new_signal": is_new_signal,
        "vol_confirmed": vol_confirmed,
        "signal_time": or_record.signal_time,
        "signal_price": or_record.signal_price,
        "pct_from_high": calculate_pct_diff(candle["close"], or_record.high),
        "pct_from_low": calculate_pct_diff(candle["close"], or_record.low),
    }


# ---------------------------------------------------------------------------
# Main scan function
# ---------------------------------------------------------------------------

async def scan_all_stocks(
    db: Session,
    fyers_service: FyersDataService,
    volume_multiplier: float = 1.5,
) -> dict:
    """
    Core scanning function. Runs every 5 minutes from 9:25 AM IST.

    For each stock with an opening range today:
      1. Fetch latest completed 5-min candle.
      2. Store in PriceHistory.
      3. Check breakout (close > OR high) or breakdown (close < OR low).
      4. Update OpeningRange status.

    Returns:
        {
          "buy": [SignalOut-like dicts],
          "sell": [...],
          "wait": [...],
          "new_signals": [...],     # signals that changed THIS cycle
          "total_scanned": int,
          "scan_time": str,
        }
    """
    date = today_ist()
    or_records: List[OpeningRange] = (
        db.query(OpeningRange)
        .filter(OpeningRange.date == date)
        .all()
    )

    if not or_records:
        logger.info("No opening range data for %s – nothing to scan.", date)
        return {
            "buy": [], "sell": [], "wait": [],
            "new_signals": [], "total_scanned": 0,
            "scan_time": now_ist().strftime("%H:%M:%S"),
        }

    logger.info("Scanning %d stocks…", len(or_records))

    semaphore = asyncio.Semaphore(_CONCURRENCY)
    tasks = [
        _scan_one_stock(rec, fyers_service, db, semaphore, volume_multiplier)
        for rec in or_records
    ]
    results = await asyncio.gather(*tasks, return_exceptions=False)

    db.commit()

    buy_list, sell_list, wait_list, new_signals = [], [], [], []

    for result in results:
        if result is None:
            continue
        if result["status"] == "BUY":
            buy_list.append(result)
        elif result["status"] == "SELL":
            sell_list.append(result)
        else:
            wait_list.append(result)

        if result["is_new_signal"]:
            new_signals.append(result)

    logger.info(
        "Scan complete – BUY: %d, SELL: %d, WAIT: %d, New signals: %d",
        len(buy_list), len(sell_list), len(wait_list), len(new_signals),
    )

    return {
        "buy": buy_list,
        "sell": sell_list,
        "wait": wait_list,
        "new_signals": new_signals,
        "total_scanned": len([r for r in results if r is not None]),
        "scan_time": now_ist().strftime("%H:%M:%S"),
    }


# ---------------------------------------------------------------------------
# Notification deduplication
# ---------------------------------------------------------------------------

def already_notified(db: Session, symbol: str, signal_type: str, date: str) -> bool:
    """
    Return True if a notification for this symbol + signal_type was already
    sent today (prevents duplicate Telegram messages).
    """
    # Notifications sent today
    from sqlalchemy import func
    count = (
        db.query(NotificationLog)
        .filter(
            NotificationLog.symbol == symbol,
            NotificationLog.signal_type == signal_type,
            func.date(NotificationLog.notified_at) == date,
        )
        .count()
    )
    return count > 0


def log_notification(
    db: Session, symbol: str, signal_type: str, message: str
) -> None:
    """Record that a notification was sent."""
    entry = NotificationLog(
        symbol=symbol,
        signal_type=signal_type,
        message=message,
    )
    db.add(entry)
    db.commit()
