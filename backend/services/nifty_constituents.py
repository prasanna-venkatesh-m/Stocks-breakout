"""Dynamic NSE index constituents with a performance-only local cache."""

import csv
import io
import logging
import time
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

NIFTY_URLS = {
    "NIFTY100": "https://nsearchives.nseindia.com/content/indices/ind_nifty100list.csv",
    "NIFTY200": "https://nsearchives.nseindia.com/content/indices/ind_nifty200list.csv",
    "NIFTY500": "https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv",
}
CACHE_DIR = Path(__file__).resolve().parents[1] / "data" / "cache" / "index_constituents"
CACHE_MAX_AGE_SECONDS = 24 * 60 * 60


def _parse_csv(text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(text))
    rows = []
    for row in reader:
        symbol = (row.get("Symbol") or row.get("SYMBOL") or "").strip().upper()
        name = (row.get("Company Name") or row.get("CompanyName") or symbol).strip()
        if symbol:
            rows.append({"symbol": symbol, "name": name or symbol})
    return rows


def get_constituents(index: str) -> list[dict]:
    index = index.upper().replace(" ", "")
    if index not in NIFTY_URLS:
        raise ValueError(f"Unsupported index: {index}")

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE_DIR / f"{index.lower()}.csv"
    should_download = (
        not cache_path.exists()
        or time.time() - cache_path.stat().st_mtime > CACHE_MAX_AGE_SECONDS
    )
    if should_download:
        try:
            response = requests.get(
                NIFTY_URLS[index],
                headers={"User-Agent": "Mozilla/5.0", "Accept": "text/csv,*/*"},
                timeout=30,
            )
            response.raise_for_status()
            rows = _parse_csv(response.text)
            if not rows:
                raise RuntimeError("Official NSE constituent download contained no symbols")
            cache_path.write_text(response.text, encoding="utf-8")
            return rows
        except Exception as exc:
            logger.warning("Dynamic %s constituent download failed: %s", index, exc)

    if cache_path.exists():
        rows = _parse_csv(cache_path.read_text(encoding="utf-8"))
        if rows:
            logger.info("Using performance cache for %s constituents", index)
            return rows
    raise RuntimeError(f"Unable to obtain {index} constituents from official NSE source or cache")
