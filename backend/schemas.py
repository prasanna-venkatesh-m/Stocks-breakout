from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Stock schemas
# ---------------------------------------------------------------------------

class StockBase(BaseModel):
    symbol: str
    name: str
    token: Optional[str] = None
    is_active: bool = True


class StockCreate(StockBase):
    pass


class StockOut(StockBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# OpeningRange schemas
# ---------------------------------------------------------------------------

class OpeningRangeBase(BaseModel):
    date: str
    symbol: str
    name: str
    high: float
    low: float
    status: str = "WAIT"
    signal_time: Optional[str] = None
    signal_price: Optional[float] = None


class OpeningRangeOut(OpeningRangeBase):
    id: int
    stock_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# PriceHistory schemas
# ---------------------------------------------------------------------------

class PriceHistoryBase(BaseModel):
    date: str
    symbol: str
    timestamp: str
    current_price: float
    candle_high: float
    candle_low: float
    volume: float
    signal: str = "NONE"


class PriceHistoryOut(PriceHistoryBase):
    id: int
    stock_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Dashboard / aggregation schemas
# ---------------------------------------------------------------------------

class DashboardSummary(BaseModel):
    total_stocks: int
    buy_signals: int
    sell_signals: int
    wait_stocks: int
    last_update: Optional[str] = None
    market_status: str                  # OPEN | CLOSED | PRE_OPEN | HOLIDAY


class SignalOut(BaseModel):
    symbol: str
    name: str
    opening_high: float
    opening_low: float
    current_price: Optional[float] = None
    price_change_pct: Optional[float] = None
    status: str                         # WAIT | BUY | SELL
    signal_time: Optional[str] = None
    signal_price: Optional[float] = None
    pct_from_high: Optional[float] = None
    pct_from_low: Optional[float] = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Settings schemas
# ---------------------------------------------------------------------------

class SettingsOut(BaseModel):
    enable_buy_notifications: bool
    enable_sell_notifications: bool
    volume_multiplier: float
    notification_threshold: float
    fyers_connected: bool
    drive_connected: bool
    telegram_configured: bool


class SettingsUpdate(BaseModel):
    enable_buy_notifications: Optional[bool] = None
    enable_sell_notifications: Optional[bool] = None
    volume_multiplier: Optional[float] = Field(None, ge=0.1, le=10.0)
    notification_threshold: Optional[float] = Field(None, ge=0.0, le=100.0)


# ---------------------------------------------------------------------------
# Auth / Drive schemas
# ---------------------------------------------------------------------------

class FyersAuthURL(BaseModel):
    auth_url: str
    message: str


class DriveStatus(BaseModel):
    connected: bool
    folder_id: Optional[str] = None
    folder_name: Optional[str] = None
    message: str


class DriveFile(BaseModel):
    file_id: str
    name: str
    created_time: str
    modified_time: str
    web_view_link: str


# ---------------------------------------------------------------------------
# Notification log
# ---------------------------------------------------------------------------

class NotificationLogOut(BaseModel):
    id: int
    symbol: str
    signal_type: str
    notified_at: datetime
    message: Optional[str] = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Generic responses
# ---------------------------------------------------------------------------

class MessageResponse(BaseModel):
    message: str
    success: bool = True


class PaginatedStocks(BaseModel):
    items: List[StockOut]
    total: int
    page: int
    page_size: int
    total_pages: int
