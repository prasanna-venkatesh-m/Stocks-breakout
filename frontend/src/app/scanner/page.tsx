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
  percentage_difference_from_high: number | null;
  percentage_difference_from_low: number | null;
  status: string;
  data_timestamp: string | null;
  data_quality: string;
  data_source: string;
  data_type: string;
};

type ScannerResponse = {
  date: string;
  index: string;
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

const money = (value: number | null) =>
  value == null ? 'MISSING' : value.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export default function ScannerPage() {
  const [date, setDate] = useState(istToday);
  const [index, setIndex] = useState('NIFTY100');
  const [filter, setFilter] = useState('ALL');
  const [search, setSearch] = useState('');
  const [sort, setSort] = useState('symbol');
  const [page, setPage] = useState(1);
  const [data, setData] = useState<ScannerResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const pageSize = 50;

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await api.get<ScannerResponse>('/scanner', { params: { date, index } });
      setData(response.data);
      setPage(1);
    } catch (err: any) {
      setData(null);
      setError(err?.response?.data?.detail || err?.message || 'Unable to load scanner data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [date, index]);

  const filtered = useMemo(() => {
    const query = search.trim().toLowerCase();
    let rows = (data?.stocks ?? []).filter(
      (row) =>
        (filter === 'ALL' || row.status === filter) &&
        (!query || row.symbol.toLowerCase().includes(query) || row.stock_name.toLowerCase().includes(query)),
    );
    rows = [...rows].sort((a, b) => {
      if (sort === 'above') return (b.percentage_difference_from_high ?? -Infinity) - (a.percentage_difference_from_high ?? -Infinity);
      if (sort === 'below') return (a.percentage_difference_from_low ?? Infinity) - (b.percentage_difference_from_low ?? Infinity);
      return a.symbol.localeCompare(b.symbol);
    });
    return rows;
  }, [data, filter, search, sort]);

  const pages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const visible = filtered.slice((page - 1) * pageSize, page * pageSize);

  const exportExcel = () => {
    window.open(`/api/scanner/export?date=${encodeURIComponent(date)}&index=${encodeURIComponent(index)}`, '_blank');
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-white">Stock Scanner</h1>
        <p className="mt-1 text-sm text-gray-400">Date-wise NSE opening-range position indicators.</p>
      </div>

      <section className="card grid gap-3 md:grid-cols-[minmax(190px,220px)_minmax(190px,220px)_1fr] md:items-end">
        <label className="text-sm text-gray-300">
          <span className="mb-2 block font-medium">Select Trading Date</span>
          <input
            type="date"
            value={date}
            max={istToday()}
            onChange={(event) => setDate(event.target.value)}
            className="w-full rounded-lg border border-gray-700 bg-gray-800 px-3 py-2 text-gray-100"
          />
        </label>
        <label className="text-sm text-gray-300">
          <span className="mb-2 block font-medium">Index / Universe</span>
          <select value={index} onChange={(event) => setIndex(event.target.value)} className="w-full rounded-lg border border-gray-700 bg-gray-800 px-3 py-2 text-gray-100">
            <option value="NIFTY100">NIFTY 100</option>
            <option value="NIFTY200">NIFTY 200</option>
            <option value="NIFTY500">NIFTY 500</option>
            <option value="ALLSUPPORTED">All supported stocks</option>
          </select>
        </label>
        <div className="flex flex-wrap gap-2 md:justify-end">
          <button type="button" onClick={load} className="btn-secondary">Refresh</button>
          <button type="button" onClick={exportExcel} className="btn-primary">Export Excel</button>
        </div>
      </section>

      <section className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {[
          ['Total', data?.total_stocks ?? 0],
          ['BUY', data?.buy_count ?? 0],
          ['SELL', data?.sell_count ?? 0],
          ['WAIT', data?.wait_count ?? 0],
        ].map(([label, count]) => (
          <div key={String(label)} className="card py-4">
            <div className="text-xs uppercase tracking-wide text-gray-500">{label}</div>
            <div className="mt-1 text-2xl font-semibold text-white">{count}</div>
          </div>
        ))}
      </section>

      <section className="card space-y-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search symbol or name..."
            className="w-full rounded-lg border border-gray-700 bg-gray-800 px-3 py-2 text-sm text-gray-100 lg:max-w-sm"
          />
          <div className="flex flex-wrap gap-2">
            {['ALL', 'BUY', 'SELL', 'WAIT'].map((value) => (
              <button key={value} type="button" onClick={() => setFilter(value)} className={`rounded-lg border px-3 py-1.5 text-sm ${filter === value ? 'border-blue-500 bg-blue-600 text-white' : 'border-gray-700 text-gray-300'}`}>
                {value}
              </button>
            ))}
            <select value={sort} onChange={(event) => setSort(event.target.value)} className="rounded-lg border border-gray-700 bg-gray-800 px-3 py-1.5 text-sm text-gray-100">
              <option value="symbol">Symbol</option>
              <option value="above">Highest % above high</option>
              <option value="below">Lowest % below low</option>
            </select>
          </div>
        </div>

        {loading && <div className="rounded-lg border border-blue-900 bg-blue-950/30 p-4 text-sm text-blue-300">Loading scanner data...</div>}
        {error && <div className="rounded-lg border border-red-900 bg-red-950/30 p-4 text-sm text-red-300">{error}</div>}

        {!loading && !error && (
          <div className="table-scroll">
            <table className="market-table">
              <thead>
                <tr>
                  <th>Stock Name</th><th>Symbol</th><th>9:20 High</th><th>9:20 Low</th><th>Current Price</th>
                  <th>Diff from High</th><th>Diff from Low</th><th>Status</th>
                </tr>
              </thead>
              <tbody>
                {visible.map((row) => (
                  <tr key={row.symbol} className={row.status === 'BUY' ? 'buy-row' : row.status === 'SELL' ? 'sell-row' : ''}>
                    <td>{row.stock_name}</td>
                    <td className="font-semibold text-gray-100">{row.symbol}</td>
                    <td>{money(row.opening_high)}</td>
                    <td>{money(row.opening_low)}</td>
                    <td>{money(row.current_price)}</td>
                    <td>{money(row.difference_from_high)} {row.percentage_difference_from_high != null && <small>({row.percentage_difference_from_high.toFixed(2)}%)</small>}</td>
                    <td>{money(row.difference_from_low)} {row.percentage_difference_from_low != null && <small>({row.percentage_difference_from_low.toFixed(2)}%)</small>}</td>
                    <td><span className={`status-badge status-${row.status.toLowerCase().replace(' ', '-')}`}>{row.status}</span><div className="mt-1 text-[11px] text-gray-500">{row.data_type} · {row.data_quality}</div></td>
                  </tr>
                ))}
                {visible.length === 0 && (
                  <tr><td colSpan={8} className="py-12 text-center text-gray-500">No stocks match the current selection.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        )}

        <div className="flex items-center justify-between text-sm text-gray-400">
          <span>{filtered.length.toLocaleString('en-IN')} rows</span>
          <div className="flex items-center gap-2">
            <button type="button" disabled={page <= 1} onClick={() => setPage((value) => value - 1)} className="btn-secondary disabled:opacity-40">Previous</button>
            <span>{page} / {pages}</span>
            <button type="button" disabled={page >= pages} onClick={() => setPage((value) => value + 1)} className="btn-secondary disabled:opacity-40">Next</button>
          </div>
        </div>
      </section>
    </div>
  );
}
