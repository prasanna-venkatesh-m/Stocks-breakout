"""
Signals router – today's signals and historical signal queries.
"""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database import get_db
from models import OpeningRange, PriceHistory
from schemas import SignalOut
from utils.ist_time import today_ist

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/signals", tags=["Signals"])


def _build_signal(
    or_record: OpeningRange,
    latest_price: Optional[float],
) -> SignalOut:
    pct_from_high = None
    pct_from_low = None

    if latest_price is not None:
        if or_record.high:
            pct_from_high = round(
                ((latest_price - or_record.high) / or_record.high) * 100, 2
            )
        if or_record.low:
            pct_from_low = round(
                ((latest_price - or_record.low) / or_record.low) * 100, 2
            )

    return SignalOut(
        symbol=or_record.symbol,
        name=or_record.name,
        opening_high=or_record.high,
        opening_low=or_record.low,
        current_price=latest_price,
        status=or_record.status,
        signal_time=or_record.signal_time,
        signal_price=or_record.signal_price,
        pct_from_high=pct_from_high,
        pct_from_low=pct_from_low,
    )


def _fetch_signals_for_date(db: Session, date: str, signal_type: Optional[str]) -> List[SignalOut]:
    """
    Fetch all opening range records for `date`, optionally filtered by signal_type,
    and enrich them with the latest price from PriceHistory.
    """
    query = db.query(OpeningRange).filter(OpeningRange.date == date)
    if signal_type:
        query = query.filter(OpeningRange.status == signal_type.upper())

    or_records = query.order_by(OpeningRange.status, OpeningRange.symbol).all()

    # Bulk-fetch latest prices for all symbols in one query
    if or_records:
        symbols = [r.symbol for r in or_records]
        # Subquery: latest PriceHistory id per symbol on this date
        from sqlalchemy import func
        latest_ids_subquery = (
            db.query(func.max(PriceHistory.id))
            .filter(PriceHistory.date == date, PriceHistory.symbol.in_(symbols))
            .group_by(PriceHistory.symbol)
            .subquery()
        )
        latest_histories = (
            db.query(PriceHistory)
            .filter(PriceHistory.id.in_(latest_ids_subquery))
            .all()
        )
        price_map = {h.symbol: h.current_price for h in latest_histories}
    else:
        price_map = {}

    return [
        _build_signal(rec, price_map.get(rec.symbol))
        for rec in or_records
    ]


@router.get("/today", response_model=List[SignalOut])
def get_today_signals(
    signal_type: Optional[str] = Query(
        None, description="Filter: BUY | SELL | WAIT"
    ),
    db: Session = Depends(get_db),
):
    """Return all signals for today with current price context."""
    date = today_ist()
    return _fetch_signals_for_date(db, date, signal_type)


@router.get("/history", response_model=List[SignalOut])
def get_signals_for_date(
    date: str = Query(..., description="Date in YYYY-MM-DD format"),
    signal_type: Optional[str] = Query(
        None, description="Filter: BUY | SELL | WAIT"
    ),
    db: Session = Depends(get_db),
):
    """Return all signals for a specific historical date."""
    # Basic date format validation
    try:
        from datetime import datetime
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=400,
            detail="Invalid date format. Use YYYY-MM-DD.",
        )
    return _fetch_signals_for_date(db, date, signal_type)
