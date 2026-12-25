"""
Telegram Bot notification service.

Sends BUY (breakout) and SELL (breakdown) alerts via the Telegram Bot API
using httpx async HTTP client.
"""

import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org/bot{token}/sendMessage"


class TelegramNotifier:
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token.strip()
        self.chat_id = str(chat_id).strip()
        self._enabled = bool(self.bot_token and self.chat_id)
        if not self._enabled:
            logger.warning(
                "TelegramNotifier: bot_token or chat_id is empty – notifications disabled."
            )

    # ------------------------------------------------------------------
    # Public notification methods
    # ------------------------------------------------------------------

    async def send_buy_alert(
        self,
        symbol: str,
        name: str,
        or_high: float,
        current_price: float,
        signal_time: str,
        volume_confirmed: bool = False,
    ) -> bool:
        """Send a BUY (breakout) alert."""
        pct_diff = ((current_price - or_high) / or_high) * 100 if or_high else 0
        confirmation_tag = " ✅ Volume Confirmed" if volume_confirmed else ""
        message = (
            f"🟢 *NSE BREAKOUT ALERT*{confirmation_tag}\n\n"
            f"Stock: {self._escape(name)}\n"
            f"Symbol: `{self._escape(symbol)}`\n"
            f"Opening Range High: ₹{or_high:,.2f}\n"
            f"Current Price: ₹{current_price:,.2f}\n"
            f"Breakout Time: {signal_time}\n"
            f"Breakout Difference: +{pct_diff:.2f}%\n"
            f"Signal: 🟢 BUY"
        )
        return await self._send_message(message)

    async def send_sell_alert(
        self,
        symbol: str,
        name: str,
        or_low: float,
        current_price: float,
        signal_time: str,
        volume_confirmed: bool = False,
    ) -> bool:
        """Send a SELL (breakdown) alert."""
        pct_diff = ((current_price - or_low) / or_low) * 100 if or_low else 0
        confirmation_tag = " ✅ Volume Confirmed" if volume_confirmed else ""
        message = (
            f"🔴 *NSE BREAKDOWN ALERT*{confirmation_tag}\n\n"
            f"Stock: {self._escape(name)}\n"
            f"Symbol: `{self._escape(symbol)}`\n"
            f"Opening Range Low: ₹{or_low:,.2f}\n"
            f"Current Price: ₹{current_price:,.2f}\n"
            f"Breakdown Time: {signal_time}\n"
            f"Breakdown Difference: {pct_diff:.2f}%\n"
            f"Signal: 🔴 SELL"
        )
        return await self._send_message(message)

    async def send_market_open(self, stock_count: int) -> bool:
        """Notify that market scanning has started."""
        message = (
            f"📈 *NSE Scanner Started*\n\n"
            f"Monitoring {stock_count} stocks\n"
            f"Opening range capture at 09:25 IST\n"
            f"Scanning every 5 minutes until 15:30 IST"
        )
        return await self._send_message(message)

    async def send_market_close(
        self, buy_count: int, sell_count: int, total: int
    ) -> bool:
        """Send end-of-day summary."""
        message = (
            f"🏁 *NSE Scanner – Market Closed*\n\n"
            f"Total Stocks Monitored: {total}\n"
            f"🟢 Breakouts (BUY): {buy_count}\n"
            f"🔴 Breakdowns (SELL): {sell_count}\n"
            f"⬜ No Signal (WAIT): {total - buy_count - sell_count}"
        )
        return await self._send_message(message)

    async def send_text(self, text: str) -> bool:
        """Send a plain text message."""
        return await self._send_message(text)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _escape(text: str) -> str:
        """Escape special Markdown v1 characters."""
        for ch in r"_*[]()~`>#+-=|{}.!":
            text = text.replace(ch, f"\\{ch}")
        return text

    async def _send_message(self, text: str) -> bool:
        """
        POST to the Telegram Bot API.
        Returns True on success, False on any error.
        """
        if not self._enabled:
            logger.debug("Telegram disabled – suppressing message: %s", text[:80])
            return False

        url = TELEGRAM_API_BASE.format(token=self.bot_token)
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        }
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                data = response.json()
                if not data.get("ok"):
                    logger.error(
                        "Telegram API returned not-ok: %s", data.get("description")
                    )
                    return False
                return True
        except httpx.HTTPStatusError as exc:
            logger.error(
                "Telegram HTTP error %d: %s", exc.response.status_code, exc.response.text
            )
        except httpx.RequestError as exc:
            logger.error("Telegram request error: %s", exc)
        except Exception as exc:
            logger.error("Unexpected Telegram error: %s", exc)
        return False
