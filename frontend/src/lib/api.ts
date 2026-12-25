import axios from 'axios';
import type { DashboardSummary, AppSettings, SignalOut } from '@/lib/types';

const api = axios.create({
  baseURL: `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api`,
  timeout: 120000,
});

export const stocksApi = {
  getSummary: (): Promise<DashboardSummary> =>
    api.get<DashboardSummary>('/stocks/summary').then((r) => r.data),

  getStocks: (filter?: string, search?: string, page = 1, limit = 100) =>
    api
      .get('/stocks', { params: { status: filter, search, page, limit } })
      .then((r) => r.data),

  getSignals: (): Promise<SignalOut[]> =>
    api.get<SignalOut[]>('/signals/today').then((r) => r.data),

  getStockDetail: (symbol: string) =>
    api.get(`/stocks/${symbol}`).then((r) => r.data),

  downloadToday: () =>
    api.get('/download/today', { responseType: 'blob' }).then((r) => r.data),
};

export const settingsApi = {
  getSettings: (): Promise<AppSettings> =>
    api.get<AppSettings>('/settings').then((r) => r.data),

  updateSettings: (data: Partial<AppSettings>) =>
    api.put('/settings', data).then((r) => r.data),

  getFyersAuthUrl: (): Promise<{ url: string }> =>
    api.get<{ url: string }>('/auth/fyers/url').then((r) => r.data),

  getDriveStatus: () => api.get('/drive/status').then((r) => r.data),
};

export default api;
