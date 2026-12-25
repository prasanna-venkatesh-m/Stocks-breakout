"""
Excel export service using openpyxl.

Generates a styled two-sheet workbook:
  Sheet 1 – Opening Range data
  Sheet 2 – Price History data

BUY rows → green fill, SELL rows → red fill, WAIT rows → grey fill.
"""

import io
import logging
from typing import List, Optional

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy.orm import Session

from models import OpeningRange, PriceHistory
from utils.ist_time import epoch_to_ist, today_ist

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Colour fills
# ---------------------------------------------------------------------------
_FILL_BUY = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")   # green
_FILL_SELL = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")   # red
_FILL_WAIT = PatternFill(start_color="EDEDED", end_color="EDEDED", fill_type="solid")   # grey
_FILL_HEADER = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid") # dark blue
_FONT_HEADER = Font(color="FFFFFF", bold=True, size=11)
_FONT_BOLD = Font(bold=True)


def _status_fill(status: str) -> PatternFill:
    if status == "BUY":
        return _FILL_BUY
    if status == "SELL":
        return _FILL_SELL
    return _FILL_WAIT


def _auto_width(ws) -> None:
    """Set reasonable column widths based on content."""
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            try:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = min(max(max_len + 2, 10), 40)


def _write_header_row(ws, headers: List[str]) -> None:
    """Write a styled header row in row 1."""
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = _FONT_HEADER
        cell.fill = _FILL_HEADER
        cell.alignment = Alignment(horizontal="center", vertical="center")


def _format_timestamp(ts_str: str) -> str:
    """Convert epoch string or ISO string to readable HH:MM IST format."""
    try:
        epoch = int(ts_str)
        dt = epoch_to_ist(epoch)
        return dt.strftime("%Y-%m-%d %H:%M")
    except (ValueError, TypeError):
        return str(ts_str)


# ---------------------------------------------------------------------------
# Sheet builders
# ---------------------------------------------------------------------------

def _build_opening_range_sheet(ws, or_records: List[OpeningRange]) -> None:
    headers = [
        "Stock Name", "Symbol", "OR High (₹)", "OR Low (₹)",
        "OR Range (₹)", "Status", "Signal Time", "Signal Price (₹)",
    ]
    _write_header_row(ws, headers)
    ws.row_dimensions[1].height = 20

    for row_idx, rec in enumerate(or_records, start=2):
        or_range = round(rec.high - rec.low, 2)
        row_data = [
            rec.name,
            rec.symbol,
            rec.high,
            rec.low,
            or_range,
            rec.status,
            rec.signal_time or "",
            rec.signal_price or "",
        ]
        fill = _status_fill(rec.status)
        for col_idx, value in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.fill = fill
            cell.alignment = Alignment(horizontal="left")
            # Right-align numeric columns
            if isinstance(value, (int, float)):
                cell.alignment = Alignment(horizontal="right")

    _auto_width(ws)
    ws.freeze_panes = "A2"


def _build_price_history_sheet(ws, history_records: List[PriceHistory]) -> None:
    headers = [
        "Stock Name", "Symbol", "Time (IST)", "Current Price (₹)",
        "Candle High (₹)", "Candle Low (₹)", "Volume", "Signal",
    ]
    _write_header_row(ws, headers)
    ws.row_dimensions[1].height = 20

    # Fetch stock name lookup – PriceHistory stores the symbol; get name via relationship
    # We pre-build a name lookup to avoid N+1
    name_map: dict = {}
    for rec in history_records:
        if rec.symbol not in name_map and hasattr(rec, "stock") and rec.stock:
            name_map[rec.symbol] = rec.stock.name

    for row_idx, rec in enumerate(history_records, start=2):
        stock_name = name_map.get(rec.symbol, rec.symbol)
        time_str = _format_timestamp(rec.timestamp)
        row_data = [
            stock_name,
            rec.symbol,
            time_str,
            rec.current_price,
            rec.candle_high,
            rec.candle_low,
            rec.volume,
            rec.signal,
        ]
        fill = _status_fill(rec.signal)
        for col_idx, value in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.fill = fill
            cell.alignment = Alignment(horizontal="left")
            if isinstance(value, (int, float)):
                cell.alignment = Alignment(horizontal="right")

    _auto_width(ws)
    ws.freeze_panes = "A2"


# ---------------------------------------------------------------------------
# Main export function
# ---------------------------------------------------------------------------

def generate_daily_excel(db: Session, date: Optional[str] = None) -> bytes:
    """
    Generate a styled two-sheet Excel workbook for the given date.

    Sheet 1 – "Opening Range"  : one row per stock
    Sheet 2 – "Price History"  : all 5-min scan entries for the day

    Returns the workbook as raw bytes suitable for HTTP streaming.
    """
    target_date = date or today_ist()

    or_records: List[OpeningRange] = (
        db.query(OpeningRange)
        .filter(OpeningRange.date == target_date)
        .order_by(OpeningRange.status, OpeningRange.symbol)
        .all()
    )

    history_records: List[PriceHistory] = (
        db.query(PriceHistory)
        .filter(PriceHistory.date == target_date)
        .order_by(PriceHistory.symbol, PriceHistory.id)
        .all()
    )

    logger.info(
        "Generating Excel for %s: %d OR records, %d history records.",
        target_date, len(or_records), len(history_records),
    )

    wb = openpyxl.Workbook()

    # ----- Sheet 1: Opening Range -----
    ws1 = wb.active
    ws1.title = "Opening Range"
    _build_opening_range_sheet(ws1, or_records)

    # ----- Sheet 2: Price History -----
    ws2 = wb.create_sheet("Price History")
    _build_price_history_sheet(ws2, history_records)

    # Serialise to bytes
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.read()
