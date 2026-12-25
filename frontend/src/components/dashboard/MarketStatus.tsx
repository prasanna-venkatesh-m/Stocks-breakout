'use client';

import { useSummary } from '@/hooks/useSummary';
import { todayIST, formatDateTime } from '@/utils/formatters';
import clsx from 'clsx';

export default function MarketStatus() {
  const { summary, isLoading } = useSummary();

  const status = summary?.market_status ?? 'Closed';
  const lastUpdate = summary?.last_update ?? null;

  const config = {
    Open: {
      dot: 'bg-green-500 animate-pulse',
      text: 'text-green-400',
      border: 'border-green-800/50',
      bg: 'bg-green-900/20',
      label: 'MARKET OPEN',
    },
    Closed: {
      dot: 'bg-red-500',
      text: 'text-red-400',
      border: 'border-red-800/50',
      bg: 'bg-red-900/20',
      label: 'MARKET CLOSED',
    },
    'Pre-Market': {
      dot: 'bg-yellow-500 animate-pulse',
      text: 'text-yellow-400',
      border: 'border-yellow-800/50',
      bg: 'bg-yellow-900/20',
      label: 'PRE-MARKET',
    },
  };

  const c = config[status] ?? config['Closed'];

  return (
    <div
      className={clsx(
        'flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-xl border px-5 py-4',
        c.bg,
        c.border
      )}
    >
      <div className="flex items-center gap-3">
        <span className={clsx('h-3 w-3 rounded-full flex-shrink-0', c.dot)} />
        <span className={clsx('text-xl font-bold tracking-wide', c.text)}>
          {isLoading ? 'LOADING…' : c.label}
        </span>
      </div>

      <div className="flex flex-col sm:items-end gap-0.5">
        <span className="text-xs text-gray-400">
          Last update:{' '}
          <span className="text-gray-300">{formatDateTime(lastUpdate)}</span>
        </span>
        <span className="text-xs text-gray-500">{todayIST()}</span>
      </div>
    </div>
  );
}
