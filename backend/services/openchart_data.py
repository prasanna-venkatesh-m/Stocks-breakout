"""Fail-closed OpenChart adapter for NSE historical candles."""

import asyncio
import logging
from datetime import datetime
from typing import Optional

import pandas as pd
from openchart import NSEData

logger = logging.getLogger(__name__)


class OpenChartDataService:
    def __init__(self):
        self._nse = NSEData()

    def _resolve_equity(self, symbol: str) -> Optional[dict]:
        symbol = symbol.strip().upper()
        expected = {symbol, f"{symbol}-EQ"}
        try:
            results = self._nse.search(symbol, "EQ")
        except Exception as exc:
            raise RuntimeError(f"OpenChart symbol search failed for {symbol}: {exc}") from exc
        if results is None or getattr(results, "empty", True):
            raise RuntimeError(f"OpenChart returned no symbol search result for {symbol}")

        found = results[
            results["symbol"].astype(str).str.upper().isin(expected)
        ]
        if found.empty:
            raise RuntimeError(
                f"OpenChart did not resolve exact NSE equity {symbol}; "
                "index or partial matches are not accepted"
            )
        row = found.iloc[0].to_dict()
        if str(row.get("type", "")).lower() not in ("equity", ""):
            raise RuntimeError(f"OpenChart resolved {symbol} as non-equity: {row}")
        return row

    def _fetch_5m_sync(self, symbol: str, date: str):
        self._resolve_equity(symbol)
        day = datetime.strptime(date, "%Y-%m-%d")
        try:
            candles = self._nse.historical(
                symbol,
                segment="EQ",
                start=day.replace(hour=9, minute=0),
                end=day.replace(hour=15, minute=35),
                interval="5m",
            )
        except Exception as exc:
            raise RuntimeError(f"OpenChart 5m request failed for {symbol}: {exc}") from exc
        if candles is None or getattr(candles, "empty", True):
            raise RuntimeError(f"OpenChart returned no 5m candles for {symbol} on {date}")

        candles = candles.reset_index()
        timestamp_column = "Timestamp" if "Timestamp" in candles else candles.columns[0]
        result = []
        for _, candle in candles.iterrows():
            timestamp = pd.Timestamp(candle[timestamp_column])
            if timestamp.tzinfo is None:
                timestamp_utc = timestamp.tz_localize("UTC")
            else:
                timestamp_utc = timestamp
            timestamp_ist = timestamp_utc.tz_convert("Asia/Kolkata")
            result.append(
                {
                    "timestamp": int(timestamp_ist.timestamp()),
                    "datetime_ist": timestamp_ist,
                    "open": float(candle["Open"]),
                    "high": float(candle["High"]),
                    "low": float(candle["Low"]),
                    "close": float(candle["Close"]),
                    "volume": float(candle["Volume"]),
                }
            )
        result.sort(key=lambda item: item["timestamp"])
        return result

    async def get_5min_candles(self, symbol: str, date: str):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._fetch_5m_sync, symbol, date)
