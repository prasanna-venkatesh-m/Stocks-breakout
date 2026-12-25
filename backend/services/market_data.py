"""
Fyers API v3 integration for fetching 5-minute OHLCV candles and live quotes.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import pytz
from fyers_apiv3 import fyersModel

from utils.ist_time import IST, epoch_to_ist, ist_to_epoch, today_ist

logger = logging.getLogger(__name__)

# Fyers API rate limit: ~10 requests/second for historical, 1000 symbols/quotes request
_HISTORICAL_REQUEST_DELAY = 0.12   # seconds between individual history calls
_QUOTES_BATCH_SIZE = 50            # symbols per quotes request (safe limit)


def _make_fyers_symbol(symbol: str) -> str:
    """Ensure symbol is in Fyers NSE EQ format: NSE:SYMBOL-EQ"""
    symbol = symbol.strip().upper()
    if symbol.startswith("NSE:") and symbol.endswith("-EQ"):
        return symbol
    if symbol.startswith("NSE:"):
        return symbol if symbol.endswith("-EQ") else symbol + "-EQ"
    if symbol.endswith("-EQ"):
        return f"NSE:{symbol}"
    return f"NSE:{symbol}-EQ"


def _day_epoch_range(date_str: str):
    """Return (start_epoch, end_epoch) for a full trading day in IST."""
    day = datetime.strptime(date_str, "%Y-%m-%d")
    start = IST.localize(day.replace(hour=9, minute=0, second=0, microsecond=0))
    end = IST.localize(day.replace(hour=15, minute=35, second=0, microsecond=0))
    return int(start.timestamp()), int(end.timestamp())


def _parse_candle(raw: list) -> dict:
    """
    Convert a Fyers candle list [epoch, open, high, low, close, volume]
    into a labelled dict with an IST datetime.
    """
    epoch, o, h, l, c, v = raw
    dt_ist = epoch_to_ist(int(epoch))
    return {
        "timestamp": int(epoch),
        "datetime_ist": dt_ist,
        "open": float(o),
        "high": float(h),
        "low": float(l),
        "close": float(c),
        "volume": float(v),
    }


class FyersDataService:
    def __init__(self, access_token: str, client_id: str):
        self.client_id = client_id
        self.access_token = access_token
        self._fyers = fyersModel.FyersModel(
            client_id=client_id,
            token=access_token,
            is_async=False,
            log_path="",
        )
        logger.info("FyersDataService initialised for client %s", client_id)

    # ------------------------------------------------------------------
    # Historical 5-minute candles
    # ------------------------------------------------------------------

    def _fetch_history_sync(self, fyers_symbol: str, range_from: int, range_to: int) -> List[dict]:
        """
        Synchronous Fyers history call. Returns a list of parsed candle dicts.
        Raises on API error so callers can handle retries.
        """
        payload = {
            "symbol": fyers_symbol,
            "resolution": "5",
            "date_format": "0",          # epoch timestamps
            "range_from": str(range_from),
            "range_to": str(range_to),
            "cont_flag": "1",
        }
        response = self._fyers.history(data=payload)
        if response.get("s") != "ok":
            raise RuntimeError(
                f"Fyers history API error for {fyers_symbol}: {response.get('message', response)}"
            )
        candles_raw = response.get("candles", [])
        return [_parse_candle(c) for c in candles_raw]

    async def get_5min_candles(self, symbol: str, date: str) -> List[dict]:
        """
        Fetch all 5-minute candles for `symbol` on `date`.
        Returns a list of candle dicts sorted by timestamp ascending.
        """
        fyers_symbol = _make_fyers_symbol(symbol)
        range_from, range_to = _day_epoch_range(date)
        try:
            loop = asyncio.get_event_loop()
            candles = await loop.run_in_executor(
                None,
                lambda: self._fetch_history_sync(fyers_symbol, range_from, range_to),
            )
            candles.sort(key=lambda c: c["timestamp"])
            return candles
        except Exception as exc:
            logger.error("get_5min_candles failed for %s on %s: %s", symbol, date, exc)
            return []

    async def get_opening_range_candle(self, symbol: str, date: str) -> Optional[dict]:
        """
        Return the 5-minute candle whose bar opens at exactly 09:20 IST
        (i.e. the 9:20–9:25 opening-range candle).
        """
        candles = await self.get_5min_candles(symbol, date)
        for candle in candles:
            dt = candle["datetime_ist"]
            if dt.hour == 9 and dt.minute == 20:
                return candle
        logger.debug("No 09:20 candle found for %s on %s (got %d candles)", symbol, date, len(candles))
        return None

    async def get_latest_completed_candle(self, symbol: str) -> Optional[dict]:
        """
        Fetch today's 5-minute candles and return the last completed one.
        A candle is 'completed' once its 5-minute window has closed, i.e. its
        open timestamp is at least 5 minutes in the past.
        """
        from utils.ist_time import now_ist
        now = now_ist()
        date_str = now.strftime("%Y-%m-%d")
        candles = await self.get_5min_candles(symbol, date_str)
        if not candles:
            return None

        # Keep only candles whose bar has fully closed
        cutoff_epoch = int((now - timedelta(minutes=5)).timestamp())
        completed = [c for c in candles if c["timestamp"] <= cutoff_epoch]
        return completed[-1] if completed else None

    # ------------------------------------------------------------------
    # Live quotes (bulk)
    # ------------------------------------------------------------------

    def _fetch_quotes_sync(self, fyers_symbols: List[str]) -> Dict[str, dict]:
        """Synchronous Fyers quotes call. Returns {fyers_symbol: quote_dict}."""
        # Fyers accepts comma-separated symbols, max ~50 per request to stay safe
        joined = ",".join(fyers_symbols)
        payload = {"symbols": joined}
        response = self._fyers.quotes(data=payload)
        if response.get("s") != "ok":
            raise RuntimeError(
                f"Fyers quotes API error: {response.get('message', response)}"
            )
        result: Dict[str, dict] = {}
        for item in response.get("d", []):
            sym = item.get("n", "")
            v = item.get("v", {})
            result[sym] = {
                "ltp": float(v.get("lp", 0)),
                "open": float(v.get("open_price", 0)),
                "high": float(v.get("high_price", 0)),
                "low": float(v.get("low_price", 0)),
                "close": float(v.get("prev_close_price", 0)),
                "volume": float(v.get("volume", 0)),
                "change": float(v.get("ch", 0)),
                "change_pct": float(v.get("chp", 0)),
            }
        return result

    async def get_quotes_bulk(self, symbols: List[str]) -> Dict[str, dict]:
        """
        Fetch live quotes for a list of NSE symbols (plain or Fyers-format).
        Batches into groups of _QUOTES_BATCH_SIZE to respect API limits.
        Returns {fyers_symbol: quote_dict}.
        """
        fyers_symbols = [_make_fyers_symbol(s) for s in symbols]
        result: Dict[str, dict] = {}
        loop = asyncio.get_event_loop()

        for i in range(0, len(fyers_symbols), _QUOTES_BATCH_SIZE):
            batch = fyers_symbols[i: i + _QUOTES_BATCH_SIZE]
            try:
                batch_result = await loop.run_in_executor(
                    None, lambda b=batch: self._fetch_quotes_sync(b)
                )
                result.update(batch_result)
            except Exception as exc:
                logger.error("get_quotes_bulk batch %d failed: %s", i // _QUOTES_BATCH_SIZE, exc)
            await asyncio.sleep(0.1)  # brief pause between batches

        return result

    # ------------------------------------------------------------------
    # Auth helpers
    # ------------------------------------------------------------------

    @staticmethod
    def generate_auth_url(client_id: str, redirect_uri: str, secret_key: str) -> str:
        """
        Generate the Fyers OAuth2 authorisation URL.
        Returns the URL the user must open in a browser.
        """
        from fyers_apiv3 import fyersModel as fm
        session = fm.SessionModel(
            client_id=client_id,
            secret_key=secret_key,
            redirect_uri=redirect_uri,
            response_type="code",
            grant_type="authorization_code",
        )
        return session.generate_authcode()

    @staticmethod
    def exchange_auth_code(
        client_id: str, secret_key: str, redirect_uri: str, auth_code: str
    ) -> str:
        """
        Exchange an authorisation code for an access token.
        Returns the access_token string.
        """
        from fyers_apiv3 import fyersModel as fm
        session = fm.SessionModel(
            client_id=client_id,
            secret_key=secret_key,
            redirect_uri=redirect_uri,
            response_type="code",
            grant_type="authorization_code",
        )
        session.set_token(auth_code)
        response = session.generate_token()
        if response.get("s") != "ok":
            raise RuntimeError(
                f"Fyers token exchange failed: {response.get('message', response)}"
            )
        return response["access_token"]
