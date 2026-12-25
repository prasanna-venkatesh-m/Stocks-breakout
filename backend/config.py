from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional


class Settings(BaseSettings):
    # Fyers API
    FYERS_CLIENT_ID: str = ""
    FYERS_SECRET_KEY: str = ""
    FYERS_REDIRECT_URI: str = "http://localhost:8000/api/auth/fyers/callback"
    FYERS_ACCESS_TOKEN: str = ""

    # Telegram
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""

    # Google Drive
    GOOGLE_CREDENTIALS_PATH: str = "credentials.json"
    GOOGLE_TOKEN_PATH: str = "token.json"

    # Database
    DATABASE_URL: str = "sqlite:///./nse_scanner.db"

    # Notification toggles
    ENABLE_BUY_NOTIFICATIONS: bool = True
    ENABLE_SELL_NOTIFICATIONS: bool = True
    VOLUME_CONFIRMATION_MULTIPLIER: float = 1.5
    NOTIFICATION_THRESHOLD_PERCENT: float = 0.0

    # Logging
    LOG_LEVEL: str = "INFO"

    # Market timing (IST, 24h format HH:MM)
    MARKET_OPEN: str = "09:15"
    MARKET_CLOSE: str = "15:30"
    OPENING_RANGE_START: str = "09:20"
    OPENING_RANGE_END: str = "09:25"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
