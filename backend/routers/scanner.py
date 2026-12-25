"""Date-wise scanner endpoints."""

import asyncio
import io
import json
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import openpyxl

from config import settings
from database import get_db
from models import Stock
from services.holiday_calendar import is_trading_day
from services.openchart_data import OpenChartDataService
from services.nifty_constituents import get_constituents
from utils.ist_time import now_ist, today_ist


router = APIRouter(prefix="/api/scanner", tags=["Scanner"])

def _validate_date(date_text: str) -> date:
    try:
        selected = datetime.strptime(date_text, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="date must use YYYY-MM-DD")
    today = datetime.strptime(today_ist(), "%Y-%m-%d").date()
    if selected > today:
        raise HTTPException(status_code=400, detail="Future dates are not supported")
    if selected.weekday() >= 5:
        raise HTTPException(status_code=409, detail="Selected date is a weekend")
    if not is_trading_day(selected):
        raise HTTPException(status_code=409, detail="Selected date is an NSE trading holiday")
    return selected


def _selected_stocks(db: Session, index: str) -> list:
    index = index.upper().replace(" ", "")
    if index in ("ALL", "ALLSUPPORTED"):
        return db.query(Stock).filter(Stock.is_active == True).order_by(Stock.symbol).all()

    if index not in ("NIFTY100", "NIFTY200", "NIFTY500"):
        raise HTTPException(status_code=400, detail=f"Unsupported index: {index}")
    try:
        constituents = get_constituents(index)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    stocks = db.query(Stock).filter(Stock.is_active == True).all()
    by_symbol = {stock.symbol.upper(): stock for stock in stocks}
    result = []
    for constituent in constituents:
        symbol = constituent["symbol"].upper()
        result.append(by_symbol.get(symbol) or SimpleNamespace(symbol=symbol, name=constituent["name"]))
    return result


def _openchart_service() -> OpenChartDataService:
    return OpenChartDataService()


async def _build_scanner_rows(db: Session, date_text: str, index: str) -> list[dict]:
    selected = _validate_date(date_text)
    stocks = _selected_stocks(db, index)
    openchart = _openchart_service()
    semaphore = asyncio.Semaphore(8)

    async def for_stock(stock: Stock) -> dict:
        async with semaphore:
            try:
                candles = await openchart.get_5min_candles(stock.symbol, date_text)
            except Exception as exc:
                candles = []
                fetch_error = str(exc)
            else:
                fetch_error = None

        opening = next(
            (
                candle
                for candle in candles
                if getattr(candle["datetime_ist"], "hour", None) == 9
                and getattr(candle["datetime_ist"], "minute", None) == 20
            ),
            None,
        )
        latest = candles[-1] if candles else None

        high = opening["high"] if opening else None
        low = opening["low"] if opening else None
        current = latest["close"] if latest else None
        timestamp = latest["datetime_ist"].isoformat() if latest else None

        diff_high = diff_low = pct_high = pct_low = None
        status = "DATA UNAVAILABLE"
        if high is not None and low is not None and current is not None:
            diff_high = round(current - high, 4)
            diff_low = round(current - low, 4)
            pct_high = round((diff_high / high) * 100, 4)
            pct_low = round((diff_low / low) * 100, 4)
            if current > high:
                status = "BUY"
            elif current < low:
                status = "SELL"
            else:
                status = "WAIT"

        data_quality = "AVAILABLE" if opening and latest else "MISSING"
        if fetch_error:
            data_quality = "ERROR"
        data_type = "HISTORICAL" if date_text != today_ist() else "LIVE/DELAYED"
        return {
            "stock_name": stock.name,
            "symbol": stock.symbol,
            "opening_high": high,
            "opening_low": low,
            "current_price": current,
            "difference_from_high": diff_high,
            "difference_from_low": diff_low,
            "percentage_difference_from_high": pct_high,
            "percentage_difference_from_low": pct_low,
            "status": status,
            "data_timestamp": timestamp,
            "data_quality": data_quality,
            "data_source": "OpenChart",
            "data_type": data_type,
            "error_message": fetch_error,
        }

    return await asyncio.gather(*(for_stock(stock) for stock in stocks))


@router.get("", response_model=None)
async def scanner(
    date: str = Query(today_ist()),
    index: str = Query("NIFTY100"),
    db: Session = Depends(get_db),
):
    rows = await _build_scanner_rows(db, date, index)
    counts = {status: sum(row["status"] == status for row in rows) for status in ("BUY", "SELL", "WAIT")}
    return {
        "date": date,
        "index": index.upper(),
        "stocks": rows,
        "total_stocks": len(rows),
        "buy_count": counts["BUY"],
        "sell_count": counts["SELL"],
        "wait_count": counts["WAIT"],
    }


@router.get("/summary", response_model=None)
async def scanner_summary(
    date: str = Query(today_ist()),
    index: str = Query("NIFTY100"),
    db: Session = Depends(get_db),
):
    rows = await _build_scanner_rows(db, date, index)
    return {
        "date": date,
        "index": index.upper(),
        "total_stocks": len(rows),
        "buy_count": sum(row["status"] == "BUY" for row in rows),
        "sell_count": sum(row["status"] == "SELL" for row in rows),
        "wait_count": sum(row["status"] == "WAIT" for row in rows),
        "missing_count": sum(row["data_quality"] != "AVAILABLE" for row in rows),
    }


@router.get("/stocks", response_model=None)
async def scanner_stocks(
    date: str = Query(today_ist()),
    index: str = Query("NIFTY100"),
    db: Session = Depends(get_db),
):
    rows = await _build_scanner_rows(db, date, index)
    return {"date": date, "index": index.upper(), "stocks": rows}


@router.get("/export")
async def scanner_export(
    date: str = Query(today_ist()),
    index: str = Query("NIFTY100"),
    db: Session = Depends(get_db),
):
    rows = await _build_scanner_rows(db, date, index)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Scanner"
    headers = list(rows[0].keys()) if rows else [
        "stock_name", "symbol", "opening_high", "opening_low", "current_price",
        "difference_from_high", "difference_from_low", "status",
    ]
    ws.append(headers)
    for row in rows:
        ws.append([row.get(header) for header in headers])
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="NSE_{date}_{index}.xlsx"'},
    )
