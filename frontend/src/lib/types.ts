export interface Stock {
  id: number;
  symbol: string;
  name: string;
  is_active: boolean;
}

export interface OpeningRangeData {
  id: number;
  date: string;
  symbol: string;
  name: string;
  high: number;
  low: number;
  status: 'BUY' | 'SELL' | 'WAIT';
  signal_time: string | null;
  signal_price: number | null;
}

export interface PriceHistoryItem {
  timestamp: string;
  current_price: number;
  candle_high: number;
  candle_low: number;
  volume: number;
  signal: 'BUY' | 'SELL' | 'WAIT' | 'NONE';
}

export interface SignalOut {
  symbol: string;
  name: string;
  opening_high: number;
  opening_low: number;
  current_price: number;
  price_change_pct: number;
  status: 'BUY' | 'SELL' | 'WAIT';
  signal_time: string | null;
  signal_price: number | null;
  pct_from_high: number;
  pct_from_low: number;
}

export interface DashboardSummary {
  total_stocks: number;
  buy_signals: number;
  sell_signals: number;
  wait_stocks: number;
  last_update: string | null;
  market_status: 'Open' | 'Closed' | 'Pre-Market';
}

export interface AppSettings {
  enable_buy_notifications: boolean;
  enable_sell_notifications: boolean;
  volume_multiplier: number;
  notification_threshold: number;
  fyers_client_id: string;
  telegram_bot_token: string;
  telegram_chat_id: string;
}

export type FilterType = 'ALL' | 'BUY' | 'SELL' | 'WAIT';
