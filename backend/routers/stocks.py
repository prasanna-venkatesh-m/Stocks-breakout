"""
Stocks router – stock listing, scanner dashboard, and per-symbol detail.
"""

import logging
import math
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from models import OpeningRange, PriceHistory, Stock
from schemas import (
    DashboardSummary,
    PaginatedStocks,
    SignalOut,
    StockOut,
)
from services.stock_universe import get_active_stocks, search_stocks
from utils.ist_time import market_status, today_ist

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/stocks", tags=["Stocks"])


# ---------------------------------------------------------------------------
# Helper: build a SignalOut from an OpeningRange record + latest history
# ---------------------------------------------------------------------------

def _build_signal_out(
    or_record: OpeningRange,
    latest_history: Optional[PriceHistory],
) -> SignalOut:
    current_price = latest_history.current_price if latest_history else None
    price_change_pct = None
    pct_from_high = None
    pct_from_low = None

    if current_price is not None:
        if or_record.high:
            pct_from_high = round(
                ((current_price - or_record.high) / or_record.high) * 100, 2
            )
        if or_record.low:
            pct_from_low = round(
                ((current_price - or_record.low) / or_record.low) * 100, 2
            )

    return SignalOut(
        symbol=or_record.symbol,
        name=or_record.name,
        opening_high=or_record.high,
        opening_low=or_record.low,
        current_price=current_price,
        price_change_pct=price_change_pct,
        status=or_record.status,
        signal_time=or_record.signal_time,
        signal_price=or_record.signal_price,
        pct_from_high=pct_from_high,
        pct_from_low=pct_from_low,
    )


def _get_latest_history(db: Session, symbol: str, date: str) -> Optional[PriceHistory]:
    return (
        db.query(PriceHistory)
        .filter(PriceHistory.symbol == symbol, PriceHistory.date == date)
        .order_by(PriceHistory.id.desc())
        .first()
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(db: Session = Depends(get_db)):
    """Return high-level counts for the dashboard."""
    date = today_ist()
    total_stocks = db.query(Stock).filter(Stock.is_active == True).count()
    buy_signals = (
        db.query(OpeningRange)
        .filter(OpeningRange.date == date, OpeningRange.status == "BUY")
        .count()
    )
    sell_signals = (
        db.query(OpeningRange)
        .filter(OpeningRange.date == date, OpeningRange.status == "SELL")
        .count()
    )
    wait_stocks = (
        db.query(OpeningRange)
        .filter(OpeningRange.date == date, OpeningRange.status == "WAIT")
        .count()
    )

    latest_history = (
        db.query(PriceHistory)
        .filter(PriceHistory.date == date)
        .order_by(PriceHistory.id.desc())
        .first()
    )
    last_update = latest_history.created_at.strftime("%H:%M:%S") if latest_history else None

    return DashboardSummary(
        total_stocks=total_stocks,
        buy_signals=buy_signals,
        sell_signals=sell_signals,
        wait_stocks=wait_stocks,
        last_update=last_update,
        market_status=market_status(),
    )


@router.get("/signals", response_model=List[SignalOut])
def get_all_signals(
    status: Optional[str] = Query(None, description="Filter by BUY / SELL / WAIT"),
    db: Session = Depends(get_db),
):
    """Return all current signals for today, optionally filtered by status."""
    date = today_ist()
    query = db.query(OpeningRange).filter(OpeningRange.date == date)
    if status:
        query = query.filter(OpeningRange.status == status.upper())
    or_records = query.order_by(OpeningRange.status, OpeningRange.symbol).all()

    results = []
    for rec in or_records:
        latest = _get_latest_history(db, rec.symbol, date)
        results.append(_build_signal_out(rec, latest))
    return results


@router.get("/search", response_model=List[StockOut])
def search_stocks_endpoint(
    q: str = Query(..., min_length=1, description="Search query (symbol or name)"),
    db: Session = Depends(get_db),
):
    """Search stocks by symbol or company name."""
    return search_stocks(db, q)


@router.get("", response_model=PaginatedStocks)
def list_stocks(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=500, description="Items per page"),
    status: Optional[str] = Query(None, description="Filter by today's signal status"),
    is_active: Optional[bool] = Query(None, description="Filter by active flag"),
    db: Session = Depends(get_db),
):
    """
    List all stocks with optional filters.
    If status is provided, only returns stocks that have a matching opening range signal today.
    """
    if status:
        date = today_ist()
        subquery = (
            db.query(OpeningRange.stock_id)
            .filter(OpeningRange.date == date, OpeningRange.status == status.upper())
            .subquery()
        )
        query = db.query(Stock).filter(Stock.id.in_(subquery))
    else:
        query = db.query(Stock)
        if is_active is not None:
            query = query.filter(Stock.is_active == is_active)

    total = query.count()
    total_pages = math.ceil(total / page_size) if total > 0 else 1
    items = (
        query.order_by(Stock.symbol)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return PaginatedStocks(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{symbol}", response_model=dict)
def get_stock_detail(symbol: str, db: Session = Depends(get_db)):
    """
    Return full detail for a single stock: metadata, today's opening range,
    and today's price history.
    """
    symbol_upper = symbol.upper()
    stock = db.query(Stock).filter(Stock.symbol == symbol_upper).first()
    if not stock:
        raise HTTPException(status_code=404, detail=f"Stock '{symbol}' not found.")

    date = today_ist()
    or_record = (
        db.query(OpeningRange)
        .filter(OpeningRange.symbol == symbol_upper, OpeningRange.date == date)
        .first()
    )
    history = (
        db.query(PriceHistory)
        .filter(PriceHistory.symbol == symbol_upper, PriceHistory.date == date)
        .order_by(PriceHistory.id.asc())
        .all()
    )

    return {
        "stock": {
            "id": stock.id,
            "symbol": stock.symbol,
            "name": stock.name,
            "token": stock.token,
            "is_active": stock.is_active,
        },
        "opening_range": {
            "date": or_record.date,
            "high": or_record.high,
            "low": or_record.low,
            "status": or_record.status,
            "signal_time": or_record.signal_time,
            "signal_price": or_record.signal_price,
        } if or_record else None,
        "price_history": [
            {
                "timestamp": h.timestamp,
                "current_price": h.current_price,
                "candle_high": h.candle_high,
                "candle_low": h.candle_low,
                "volume": h.volume,
                "signal": h.signal,
            }
            for h in history
        ],
    }
