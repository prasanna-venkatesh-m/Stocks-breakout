'use client';

import { useEffect, useMemo, useState } from 'react';
import api from '@/lib/api';

type ScannerRow = {
  stock_name: string;
  symbol: string;
  opening_high: number | null;
  opening_low: number | null;
  current_price: number | null;
  difference_from_high: number | null;
  difference_from_low: number | null;
  status: string;
  data_type: string;
  data_quality: string;
  error_message?: string | null;
};

type ScannerResponse = {
  date: string;
  stocks: ScannerRow[];
  total_stocks: number;
  buy_count: number;
  sell_count: number;
  wait_count: number;
};

function istToday() {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Kolkata',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(new Date());
  const get = (type: string) => parts.find((part) => part.type === type)?.value;
  return `${get('year')}-${get('month')}-${get('day')}`;
}

const displayNumber = (value: number | null) =>
  value == null ? 'DATA MISSING' : value.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export default function DateWiseScanner() {
  const [date, setDate] = useState(istToday);
  const [index, setIndex] = useState('NIFTY100');
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('ALL');
  const [data, setData] = useState<ScannerResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await api.get<ScannerResponse>(
        '/scanner',
        {
          params: { date, index },
          timeout: 120000,
        },
      );
      setData(response.data);
    } catch (err: any) {
      setData(null);
      setError(err?.response?.data?.detail || err?.message || 'Unable to load scanner records.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [date, index]);

  const rows = useMemo(() => {
    const query = search.trim().toLowerCase();
    return (data?.stocks ?? []).filter((row) =>
      (filter === 'ALL' || row.status === filter) &&
      (!query || row.symbol.toLowerCase().includes(query) || row.stock_name.toLowerCase().includes(query)),
    );
  }, [data, filter, search]);

  const exportExcel = () =>
    window.open(`/api/scanner/export?date=${encodeURIComponent(date)}&index=${encodeURIComponent(index)}`, '_blank');

  return (
    <section className="space-y-4">
      <div className="card grid gap-3 md:grid-cols-[220px_220px_1fr] md:items-end">
        <label className="text-sm text-gray-300">
          <span className="mb-2 block font-medium">Select Trading Date</span>
          <input type="date" value={date} max={istToday()} onChange={(event) => setDate(event.target.value)} className="w-full rounded-lg border border-gray-700 bg-gray-800 px-3 py-2 text-gray-100" />
        </label>
        <label className="text-sm text-gray-300">
          <span className="mb-2 block font-medium">Index</span>
          <select value={index} onChange={(event) => setIndex(event.target.value)} className="w-full rounded-lg border border-gray-700 bg-gray-800 px-3 py-2 text-gray-100">
            <option value="NIFTY100">NIFTY 100</option>
            <option value="NIFTY200">NIFTY 200</option>
            <option value="NIFTY500">NIFTY 500</option>
            <option value="ALLSUPPORTED">All supported stocks</option>
          </select>
        </label>
        <div className="flex gap-2 md:justify-end">
          <button type="button" onClick={load} className="btn-secondary">Refresh</button>
          <button type="button" onClick={exportExcel} className="btn-primary">Download Excel</button>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {[['Total', data?.total_stocks ?? 0], ['BUY', data?.buy_count ?? 0], ['SELL', data?.sell_count ?? 0], ['WAIT', data?.wait_count ?? 0]].map(([label, value]) => (
          <div key={String(label)} className="card py-4">
            <div className="text-xs uppercase text-gray-500">{label}</div>
            <div className="mt-1 text-2xl font-semibold text-white">{value}</div>
          </div>
        ))}
      </div>

      <div className="card space-y-4">
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search stock or symbol" className="w-full rounded-lg border border-gray-700 bg-gray-800 px-3 py-2 text-sm text-gray-100 md:max-w-sm" />
          <div className="flex gap-2">
            {['ALL', 'BUY', 'SELL', 'WAIT'].map((value) => (
              <button key={value} type="button" onClick={() => setFilter(value)} className={`rounded-lg border px-3 py-1.5 text-sm ${filter === value ? 'border-blue-500 bg-blue-600 text-white' : 'border-gray-700 text-gray-300'}`}>{value}</button>
            ))}
          </div>
        </div>

        {loading && <div className="rounded-lg border border-blue-900 bg-blue-950/30 p-4 text-sm text-blue-300">Loading records for {date}...</div>}
        {error && <div className="rounded-lg border border-red-900 bg-red-950/30 p-4 text-sm text-red-300">{error}</div>}

        {!loading && !error && (
          <div className="table-scroll">
            <table className="market-table">
              <thead>
                <tr>
                  <th>Stock Name</th><th>Symbol</th><th>9:20-9:25 High</th><th>9:20-9:25 Low</th><th>Current Price</th><th>Diff from High</th><th>Diff from Low</th><th>Status</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={`${date}-${row.symbol}`} className={row.status === 'BUY' ? 'buy-row' : row.status === 'SELL' ? 'sell-row' : ''}>
                    <td>{row.stock_name}</td>
                    <td className="font-semibold">{row.symbol}</td>
                    <td>{displayNumber(row.opening_high)}</td>
                    <td>{displayNumber(row.opening_low)}</td>
                    <td>{displayNumber(row.current_price)}</td>
                    <td>{displayNumber(row.difference_from_high)}</td>
                    <td>{displayNumber(row.difference_from_low)}</td>
                    <td>
                      <span className={`status-badge status-${row.status.toLowerCase().replace(' ', '-')}`}>{row.status}</span>
                      <div className="mt-1 text-[11px] text-gray-500">{row.data_type} · {row.data_quality}</div>
                      {row.error_message && <div className="mt-1 max-w-xs whitespace-normal text-[11px] text-red-300" title={row.error_message}>{row.error_message}</div>}
                    </td>
                  </tr>
                ))}
                {rows.length === 0 && <tr><td colSpan={8} className="py-12 text-center text-gray-500">No records match this selection.</td></tr>}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
