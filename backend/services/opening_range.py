"""
Opening range capture service.

The 9:20–9:25 five-minute candle defines the opening range (OR) for each stock.
This module fetches that candle and stores it in the OpeningRange table.
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from models import OpeningRange, Stock
from services.market_data import FyersDataService
from services.stock_universe import get_active_stocks
from utils.ist_time import today_ist

logger = logging.getLogger(__name__)

# Concurrency limit: avoid hammering Fyers with hundreds of parallel requests
_CONCURRENCY = 10
# Delay (seconds) between individual stock requests inside a batch
_INTER_REQUEST_DELAY = 0.12


async def _fetch_or_for_stock(
    stock: Stock,
    fyers_service: FyersDataService,
    date: str,
    semaphore: asyncio.Semaphore,
) -> Optional[dict]:
    """
    Fetch the opening-range candle for one stock.
    Returns a dict with high/low or None on failure.
    """
    async with semaphore:
        try:
            candle = await fyers_service.get_opening_range_candle(stock.symbol, date)
            await asyncio.sleep(_INTER_REQUEST_DELAY)
            if candle is None:
                logger.debug("No OR candle for %s on %s", stock.symbol, date)
                return None
            return {
                "stock": stock,
                "high": candle["high"],
                "low": candle["low"],
                "candle": candle,
            }
        except Exception as exc:
            logger.error("OR fetch failed for %s: %s", stock.symbol, exc)
            return None


async def capture_opening_range(db: Session, fyers_service: FyersDataService) -> int:
    """
    Runs at 9:25 AM IST on trading days.
    For each active stock fetches the 9:20–9:25 five-minute candle and stores
    it in the OpeningRange table with status=WAIT.
    Returns the number of stocks successfully processed.
    """
    date = today_ist()
    stocks: List[Stock] = get_active_stocks(db)

    if not stocks:
        logger.warning("No active stocks found – skipping opening range capture.")
        return 0

    logger.info(
        "Capturing opening range for %d stocks on %s…", len(stocks), date
    )

    semaphore = asyncio.Semaphore(_CONCURRENCY)
    tasks = [
        _fetch_or_for_stock(stock, fyers_service, date, semaphore)
        for stock in stocks
    ]
    results = await asyncio.gather(*tasks, return_exceptions=False)

    processed = 0
    for result in results:
        if result is None:
            continue
        stock: Stock = result["stock"]

        # Upsert: update if already exists for today
        existing = (
            db.query(OpeningRange)
            .filter(OpeningRange.date == date, OpeningRange.stock_id == stock.id)
            .first()
        )
        if existing:
            existing.high = result["high"]
            existing.low = result["low"]
            existing.status = "WAIT"
            existing.signal_time = None
            existing.signal_price = None
        else:
            or_record = OpeningRange(
                date=date,
                stock_id=stock.id,
                symbol=stock.symbol,
                name=stock.name,
                high=result["high"],
                low=result["low"],
                status="WAIT",
            )
            db.add(or_record)

        processed += 1
        if processed % 200 == 0:
            db.commit()
            logger.debug("Committed %d opening range records.", processed)

    db.commit()
    logger.info(
        "Opening range capture complete: %d / %d stocks.", processed, len(stocks)
    )
    return processed


def get_opening_range(
    db: Session, symbol: str, date: str
) -> Optional[OpeningRange]:
    """Return the stored OpeningRange record for a symbol on a given date."""
    return (
        db.query(OpeningRange)
        .filter(OpeningRange.symbol == symbol.upper(), OpeningRange.date == date)
        .first()
    )


def get_today_opening_ranges(db: Session) -> List[OpeningRange]:
    """Return all opening range records for today."""
    return (
        db.query(OpeningRange)
        .filter(OpeningRange.date == today_ist())
        .order_by(OpeningRange.symbol)
        .all()
    )


def has_opening_range_data(db: Session, date: Optional[str] = None) -> bool:
    """Return True if any opening range data exists for the given date."""
    target_date = date or today_ist()
    count = (
        db.query(OpeningRange).filter(OpeningRange.date == target_date).count()
    )
    return count > 0
