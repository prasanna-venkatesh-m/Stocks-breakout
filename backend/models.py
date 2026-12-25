from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Date,
    ForeignKey, UniqueConstraint, Index, Text,
)
from sqlalchemy.orm import relationship
from database import Base


class Stock(Base):
    __tablename__ = "stocks"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    # Fyers instrument token / Angel One token stored as string
    token = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    opening_ranges = relationship("OpeningRange", back_populates="stock", cascade="all, delete-orphan")
    price_histories = relationship("PriceHistory", back_populates="stock", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Stock {self.symbol}>"


class OpeningRange(Base):
    __tablename__ = "opening_ranges"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(String(10), nullable=False, index=True)          # YYYY-MM-DD
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False)
    symbol = Column(String(50), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    # Status: WAIT | BUY | SELL
    status = Column(String(10), default="WAIT", nullable=False)
    signal_time = Column(String(20), nullable=True)                # HH:MM IST when signal fired
    signal_price = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    stock = relationship("Stock", back_populates="opening_ranges")

    __table_args__ = (
        UniqueConstraint("date", "stock_id", name="uq_opening_range_date_stock"),
        Index("ix_opening_range_date_symbol", "date", "symbol"),
    )

    def __repr__(self):
        return f"<OpeningRange {self.symbol} {self.date} {self.status}>"


class PriceHistory(Base):
    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(String(10), nullable=False, index=True)          # YYYY-MM-DD
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False)
    symbol = Column(String(50), nullable=False, index=True)
    timestamp = Column(String(20), nullable=False)                 # ISO or epoch string
    current_price = Column(Float, nullable=False)
    candle_high = Column(Float, nullable=False)
    candle_low = Column(Float, nullable=False)
    volume = Column(Float, nullable=False, default=0)
    # Signal at the time of this data point
    signal = Column(String(10), default="NONE", nullable=False)    # WAIT | BUY | SELL | NONE
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    stock = relationship("Stock", back_populates="price_histories")

    __table_args__ = (
        Index("ix_price_history_date_symbol", "date", "symbol"),
    )

    def __repr__(self):
        return f"<PriceHistory {self.symbol} {self.timestamp} {self.signal}>"


class AppSettings(Base):
    __tablename__ = "app_settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<AppSettings {self.key}={self.value}>"


class NotificationLog(Base):
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(50), nullable=False, index=True)
    signal_type = Column(String(10), nullable=False)               # BUY | SELL
    notified_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    message = Column(Text, nullable=True)

    __table_args__ = (
        Index("ix_notification_log_symbol_signal", "symbol", "signal_type"),
    )

    def __repr__(self):
        return f"<NotificationLog {self.symbol} {self.signal_type}>"
