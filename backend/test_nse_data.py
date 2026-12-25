"""Standalone OpenChart NSE connectivity test.

This test intentionally fails closed: if OpenChart cannot resolve an exact NSE
equity symbol, no candle request is made and the result is recorded as
unavailable. It must not substitute an index or another symbol.
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
from openchart import NSEData


SYMBOLS = ("RELIANCE", "INFY", "TCS")
IST = ZoneInfo("Asia/Kolkata")
OUTPUT = Path(__file__).resolve().parent / "data" / "openchart_nse_test.csv"


def previous_weekday() -> datetime:
    day = datetime.now(IST).date()
    day -= timedelta(days=1)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return datetime(day.year, day.month, day.day)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--date",
        help="Trading date (YYYY-MM-DD). Defaults to the previous weekday.",
    )
    parser.add_argument(
        "--interval",
        choices=("1m", "5m"),
        action="append",
        help="Interval to test. May be supplied more than once.",
    )
    return parser.parse_args()


def day_bounds(trading_date: str) -> tuple[datetime, datetime]:
    day = datetime.strptime(trading_date, "%Y-%m-%d").replace(tzinfo=IST)
    start = day.replace(hour=9, minute=0, second=0, microsecond=0)
    end = day.replace(hour=15, minute=35, second=0, microsecond=0)
    return start, end


def exact_equity(client: NSEData, symbol: str):
    results = client.search(symbol, "EQ")
    if results is None or results.empty:
        return None

    normalized = results["symbol"].astype(str).str.upper()
    matches = results[
        normalized.isin((symbol.upper(), f"{symbol.upper()}-EQ"))
    ]
    if matches.empty:
        return None
    return matches.iloc[0].to_dict()


def main() -> int:
    args = parse_args()
    trading_date = args.date or previous_weekday().strftime("%Y-%m-%d")
    intervals = args.interval or ["1m", "5m"]
    start, end = day_bounds(trading_date)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    client = NSEData()
    rows: list[dict] = []
    succeeded = True

    for symbol in SYMBOLS:
        instrument = exact_equity(client, symbol)
        if instrument is None:
            for interval in intervals:
                rows.append(
                    {
                        "symbol": symbol,
                        "interval": interval,
                        "timestamp": "",
                        "open": "",
                        "high": "",
                        "low": "",
                        "close": "",
                        "volume": "",
                        "data_available": False,
                        "status": "EXACT_SYMBOL_NOT_RESOLVED_BY_OPENCHART",
                    }
                )
            succeeded = False
            continue

        for interval in intervals:
            try:
                candles = client.historical(
                    symbol,
                    segment="EQ",
                    start=start,
                    end=end,
                    interval=interval,
                )
                if candles is None or candles.empty:
                    rows.append(
                        {
                            "symbol": symbol,
                            "interval": interval,
                            "timestamp": "",
                            "open": "",
                            "high": "",
                            "low": "",
                            "close": "",
                            "volume": "",
                            "data_available": False,
                            "status": "NO_DATA",
                        }
                    )
                    succeeded = False
                    continue

                for timestamp, candle in candles.iterrows():
                    rows.append(
                        {
                            "symbol": symbol,
                            "interval": interval,
                            "timestamp": str(timestamp),
                            "open": candle.get("Open", ""),
                            "high": candle.get("High", ""),
                            "low": candle.get("Low", ""),
                            "close": candle.get("Close", ""),
                            "volume": candle.get("Volume", ""),
                            "data_available": True,
                            "status": "OK",
                        }
                    )
            except Exception as exc:
                rows.append(
                    {
                        "symbol": symbol,
                        "interval": interval,
                        "timestamp": "",
                        "open": "",
                        "high": "",
                        "low": "",
                        "close": "",
                        "volume": "",
                        "data_available": False,
                        "status": f"{type(exc).__name__}: {exc}",
                    }
                )
                succeeded = False

    fieldnames = [
        "symbol",
        "interval",
        "timestamp",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "data_available",
        "status",
    ]
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    for row in rows:
        print(
            f"{row['symbol']} | {row['interval']} | {row['timestamp']} | "
            f"O={row['open']} H={row['high']} L={row['low']} "
            f"C={row['close']} V={row['volume']} | "
            f"available={row['data_available']} | {row['status']}"
        )
    print(f"Results CSV: {OUTPUT}")
    return 0 if succeeded else 1


if __name__ == "__main__":
    raise SystemExit(main())
