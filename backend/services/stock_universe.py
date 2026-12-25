"""
NSE stock universe management.

Downloads the Angel One SmartAPI master JSON, filters for NSE EQ segment,
and upserts into the Stock table. Falls back to a minimal set if download fails.
"""

import asyncio
import logging
from typing import List, Optional

import httpx
from sqlalchemy.orm import Session

from models import Stock
from utils.retry import async_retry

logger = logging.getLogger(__name__)

ANGEL_ONE_MASTER_URL = (
    "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
)

# Fyers symbol format for NSE equities: NSE:{symbol}-EQ
def to_fyers_symbol(symbol: str) -> str:
    """Convert a plain NSE symbol to Fyers format."""
    symbol = symbol.strip()
    if symbol.endswith("-EQ"):
        return f"NSE:{symbol}"
    return f"NSE:{symbol}-EQ"


def _parse_angel_one_record(item: dict) -> Optional[dict]:
    """
    Parse a single record from the Angel One master JSON.
    Returns a normalised dict or None if the record should be skipped.
    """
    try:
        exch_seg = str(item.get("exch_seg", "")).upper()
        inst_type = str(item.get("instrumenttype", "")).upper()
        symbol_raw = str(item.get("symbol", "")).strip()

        # Accept NSE EQ instruments
        if exch_seg != "NSE":
            return None
        if inst_type not in ("EQ", "") and not symbol_raw.endswith("-EQ"):
            return None
        # Some records have empty instrumenttype but symbol ends with "-EQ"
        if inst_type not in ("EQ",) and not symbol_raw.endswith("-EQ"):
            return None

        # Normalise symbol – strip the "-EQ" suffix for the stored symbol
        if symbol_raw.endswith("-EQ"):
            clean_symbol = symbol_raw[:-3]
        else:
            clean_symbol = symbol_raw

        name = str(item.get("name", clean_symbol)).strip() or clean_symbol
        token = str(item.get("token", "")).strip()

        return {
            "symbol": clean_symbol,
            "name": name,
            "token": token or None,
        }
    except Exception as exc:
        logger.debug("Skipping Angel One record %s: %s", item, exc)
        return None


@async_retry(max_attempts=3, delay=2.0, backoff=2.0, exceptions=(Exception,))
async def _download_master_json() -> List[dict]:
    """Download the Angel One scrip master JSON."""
    async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
        logger.info("Downloading Angel One scrip master from %s", ANGEL_ONE_MASTER_URL)
        response = await client.get(ANGEL_ONE_MASTER_URL)
        response.raise_for_status()
        return response.json()


async def fetch_and_store_stock_universe(db: Session) -> int:
    """
    Download the Angel One SmartAPI master, filter NSE EQ stocks, and upsert
    into the Stock table. Returns the count of active stocks stored.
    """
    try:
        raw_records = await _download_master_json()
        logger.info("Downloaded %d total records from Angel One master.", len(raw_records))
    except Exception as exc:
        logger.error("Failed to download Angel One master: %s. Keeping existing stocks.", exc)
        return db.query(Stock).filter(Stock.is_active == True).count()

    parsed: List[dict] = []
    seen_symbols = set()
    for item in raw_records:
        record = _parse_angel_one_record(item)
        if record and record["symbol"] not in seen_symbols:
            seen_symbols.add(record["symbol"])
            parsed.append(record)

    logger.info("Parsed %d unique NSE EQ stocks from Angel One master.", len(parsed))

    if not parsed:
        logger.warning("No NSE EQ stocks parsed – keeping existing database records.")
        return db.query(Stock).filter(Stock.is_active == True).count()

    # Deactivate all first, then reactivate matched ones (handles delisted stocks)
    db.query(Stock).update({Stock.is_active: False})
    db.flush()

    upserted = 0
    for record in parsed:
        existing = db.query(Stock).filter(Stock.symbol == record["symbol"]).first()
        if existing:
            existing.name = record["name"]
            existing.token = record["token"]
            existing.is_active = True
        else:
            new_stock = Stock(
                symbol=record["symbol"],
                name=record["name"],
                token=record["token"],
                is_active=True,
            )
            db.add(new_stock)
        upserted += 1

        # Commit in batches to avoid huge transactions
        if upserted % 500 == 0:
            db.commit()
            logger.debug("Upserted %d stocks so far…", upserted)

    db.commit()
    active_count = db.query(Stock).filter(Stock.is_active == True).count()
    logger.info("Stock universe updated: %d active NSE EQ stocks in database.", active_count)
    return active_count


def get_active_stocks(db: Session) -> List[Stock]:
    """Return all currently active stocks from the database."""
    return db.query(Stock).filter(Stock.is_active == True).order_by(Stock.symbol).all()


def get_stock_by_symbol(db: Session, symbol: str) -> Optional[Stock]:
    """Return a single Stock by its symbol (case-insensitive)."""
    return db.query(Stock).filter(
        Stock.symbol == symbol.upper().strip()
    ).first()


def search_stocks(db: Session, query: str, limit: int = 50) -> List[Stock]:
    """Search stocks by symbol or name prefix/contains match."""
    q = f"%{query.upper()}%"
    return (
        db.query(Stock)
        .filter(
            Stock.is_active == True,
            (Stock.symbol.like(q)) | (Stock.name.like(q)),  # type: ignore[operator]
        )
        .order_by(Stock.symbol)
        .limit(limit)
        .all()
    )
