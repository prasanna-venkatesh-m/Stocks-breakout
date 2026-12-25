"""
NSE trading holiday detection.

Maintains a hardcoded 2025 holiday list as the primary source and attempts
to refresh from NSE's public API when possible.
"""

import logging
from datetime import date, datetime
from typing import Set

import requests

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 2025 NSE trading holidays (hardcoded fallback)
# ---------------------------------------------------------------------------
_HOLIDAYS_2025: Set[date] = {
    date(2025, 1, 26),   # Republic Day
    date(2025, 2, 26),   # Mahashivratri
    date(2025, 3, 14),   # Holi
    date(2025, 3, 31),   # Id-Ul-Fitr
    date(2025, 4, 10),   # Shri Ram Navami
    date(2025, 4, 14),   # Dr. Baba Saheb Ambedkar Jayanti
    date(2025, 4, 18),   # Good Friday
    date(2025, 5, 1),    # Maharashtra Day
    date(2025, 8, 15),   # Independence Day
    date(2025, 8, 27),   # Ganesh Chaturthi
    date(2025, 10, 2),   # Mahatma Gandhi Jayanti / Dussehra
    date(2025, 10, 21),  # Diwali Laxmi Pujan
    date(2025, 10, 22),  # Diwali-Balipratipada
    date(2025, 11, 5),   # Prakash Gurpurb Sri Guru Nanak Dev Ji
    date(2025, 12, 25),  # Christmas
}

# Cache fetched holidays so we don't hit NSE on every call
_fetched_holidays: Set[date] = set()
_fetch_attempted: bool = False

NSE_HOLIDAY_API = "https://www.nseindia.com/api/holiday-master?type=trading"


def _fetch_nse_holidays() -> Set[date]:
    """
    Try to fetch the current year's trading holidays from NSE India.
    Returns an empty set on any failure (the hardcoded set is used as fallback).
    """
    holidays: Set[date] = set()
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json",
        "Referer": "https://www.nseindia.com/",
    }
    try:
        session = requests.Session()
        # NSE requires a session cookie from the main page first
        session.get("https://www.nseindia.com", headers=headers, timeout=10)
        response = session.get(NSE_HOLIDAY_API, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        # NSE API returns {"CM": [...], "FO": [...], ...}
        # We care about the CM (cash market) segment
        cm_holidays = data.get("CM", [])
        for item in cm_holidays:
            # Fields: tradingDate e.g. "26-Jan-2025", description
            trading_date_str = item.get("tradingDate", "")
            if trading_date_str:
                try:
                    holiday_date = datetime.strptime(trading_date_str, "%d-%b-%Y").date()
                    holidays.add(holiday_date)
                except ValueError:
                    logger.debug("Could not parse NSE holiday date: %s", trading_date_str)

        logger.info("Fetched %d NSE trading holidays from API.", len(holidays))
    except Exception as exc:
        logger.warning("Could not fetch NSE holidays from API: %s. Using hardcoded list.", exc)

    return holidays


def _ensure_fetched() -> None:
    """Fetch holidays from NSE once per process lifetime."""
    global _fetched_holidays, _fetch_attempted
    if not _fetch_attempted:
        _fetch_attempted = True
        _fetched_holidays = _fetch_nse_holidays()


def _get_all_holidays() -> Set[date]:
    """Return the union of hardcoded and API-fetched holidays."""
    _ensure_fetched()
    return _HOLIDAYS_2025 | _fetched_holidays


def is_trading_holiday(check_date: date) -> bool:
    """Return True if the given date is an NSE trading holiday."""
    return check_date in _get_all_holidays()


def is_trading_day(check_date: date) -> bool:
    """
    Return True if the given date is a valid NSE trading day
    (weekday that is not a declared holiday).
    """
    # Weekends are never trading days
    if check_date.weekday() >= 5:  # 5=Saturday, 6=Sunday
        return False
    return not is_trading_holiday(check_date)


def is_today_trading_day() -> bool:
    """Convenience wrapper for the current IST date."""
    from utils.ist_time import today_ist
    today = datetime.strptime(today_ist(), "%Y-%m-%d").date()
    return is_trading_day(today)


def refresh_holidays() -> int:
    """Force a refresh of the holiday list from NSE API. Returns count of fetched dates."""
    global _fetched_holidays, _fetch_attempted
    _fetch_attempted = False
    _ensure_fetched()
    return len(_fetched_holidays)
