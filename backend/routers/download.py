"""
Download router – serve daily Excel files as HTTP downloads.
"""

import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from database import get_db
from models import OpeningRange
from services.excel_export import generate_daily_excel
from utils.ist_time import today_ist

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/download", tags=["Download"])


def _validate_date(date: str) -> None:
    """Raise HTTPException 400 if date is not a valid YYYY-MM-DD string."""
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid date format '{date}'. Use YYYY-MM-DD.",
        )


def _ensure_data_exists(db: Session, date: str) -> None:
    """Raise HTTPException 404 if no opening range data exists for the date."""
    count = (
        db.query(OpeningRange).filter(OpeningRange.date == date).count()
    )
    if count == 0:
        raise HTTPException(
            status_code=404,
            detail=f"No scanner data found for {date}. Market may not have been open.",
        )


@router.get("/today")
def download_today_excel(db: Session = Depends(get_db)):
    """Download today's NSE scanner Excel file."""
    date = today_ist()
    _ensure_data_exists(db, date)
    try:
        excel_bytes = generate_daily_excel(db, date)
    except Exception as exc:
        logger.error("Excel generation failed for %s: %s", date, exc)
        raise HTTPException(status_code=500, detail=f"Excel generation failed: {exc}")

    filename = f"NSE_{date}.xlsx"
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(excel_bytes)),
        },
    )


@router.get("/{date}")
def download_excel_by_date(date: str, db: Session = Depends(get_db)):
    """Download the NSE scanner Excel file for a specific date (YYYY-MM-DD)."""
    _validate_date(date)
    _ensure_data_exists(db, date)
    try:
        excel_bytes = generate_daily_excel(db, date)
    except Exception as exc:
        logger.error("Excel generation failed for %s: %s", date, exc)
        raise HTTPException(status_code=500, detail=f"Excel generation failed: {exc}")

    filename = f"NSE_{date}.xlsx"
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(excel_bytes)),
        },
    )
