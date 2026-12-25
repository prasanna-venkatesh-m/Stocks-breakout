from datetime import datetime
import pytz

IST = pytz.timezone("Asia/Kolkata")


def now_ist() -> datetime:
    """Return the current datetime in IST (timezone-aware)."""
    return datetime.now(IST)


def to_ist(dt: datetime) -> datetime:
    """Convert a datetime to IST. If naive, assume it is already IST."""
    if dt.tzinfo is None:
        return IST.localize(dt)
    return dt.astimezone(IST)


def is_market_open() -> bool:
    """Return True if the current IST time is within regular market hours (9:15-15:30)."""
    now = now_ist()
    if now.weekday() >= 5:  # Saturday=5, Sunday=6
        return False
    market_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
    market_close = now.replace(hour=15, minute=30, second=0, microsecond=0)
    return market_open <= now <= market_close


def is_opening_range_time() -> bool:
    """Return True during the 9:20–9:25 opening-range capture window."""
    now = now_ist()
    if now.weekday() >= 5:
        return False
    start = now.replace(hour=9, minute=20, second=0, microsecond=0)
    end = now.replace(hour=9, minute=25, second=0, microsecond=0)
    return start <= now <= end


def is_monitoring_time() -> bool:
    """Return True when the scanner should be active (9:25–15:30)."""
    now = now_ist()
    if now.weekday() >= 5:
        return False
    start = now.replace(hour=9, minute=25, second=0, microsecond=0)
    end = now.replace(hour=15, minute=30, second=0, microsecond=0)
    return start <= now <= end


def today_ist() -> str:
    """Return today's date in IST as 'YYYY-MM-DD'."""
    return now_ist().strftime("%Y-%m-%d")


def format_time_ist(dt: datetime) -> str:
    """Format a datetime as HH:MM IST."""
    return to_ist(dt).strftime("%H:%M")


def epoch_to_ist(epoch: int) -> datetime:
    """Convert a Unix epoch (seconds) to an IST-aware datetime."""
    utc_dt = datetime.utcfromtimestamp(epoch).replace(tzinfo=pytz.utc)
    return utc_dt.astimezone(IST)


def ist_to_epoch(dt: datetime) -> int:
    """Convert an IST datetime to Unix epoch seconds."""
    aware = to_ist(dt)
    return int(aware.timestamp())


def market_status() -> str:
    """Return a human-readable market status string."""
    now = now_ist()
    if now.weekday() >= 5:
        return "CLOSED"

    pre_open_start = now.replace(hour=9, minute=0, second=0, microsecond=0)
    pre_open_end = now.replace(hour=9, minute=15, second=0, microsecond=0)
    market_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
    market_close = now.replace(hour=15, minute=30, second=0, microsecond=0)

    if pre_open_start <= now < pre_open_end:
        return "PRE_OPEN"
    if market_open <= now <= market_close:
        return "OPEN"
    return "CLOSED"
