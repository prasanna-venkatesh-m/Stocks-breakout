'use client';

import { useSignals } from '@/hooks/useSignals';
import SignalBadge from '@/components/scanner/SignalBadge';
import ErrorMessage from '@/components/ui/ErrorMessage';
import { formatPrice, formatPct, formatTime } from '@/utils/formatters';
import type { SignalOut } from '@/lib/types';

function SkeletonRow() {
  return (
    <tr className="border-t border-gray-800">
      {Array.from({ length: 7 }).map((_, i) => (
        <td key={i} className="table-cell">
          <div className="h-4 bg-gray-800 rounded animate-pulse" />
        </td>
      ))}
    </tr>
  );
}

function SignalRow({ signal }: { signal: SignalOut }) {
  const pctDiff =
    signal.status === 'BUY' ? signal.pct_from_high : signal.pct_from_low;

  return (
    <tr className="border-t border-gray-800 hover:bg-gray-800/40 transition-colors">
      <td className="table-cell font-mono font-semibold text-white">
        {signal.symbol}
      </td>
      <td className="table-cell text-gray-300 max-w-[160px] truncate">
        {signal.name}
      </td>
      <td className="table-cell">
        <SignalBadge status={signal.status} />
      </td>
      <td className="table-cell text-gray-300">
        <span className="text-green-400">{formatPrice(signal.opening_high)}</span>
        {' / '}
        <span className="text-red-400">{formatPrice(signal.opening_low)}</span>
      </td>
      <td className="table-cell text-gray-200">{formatPrice(signal.current_price)}</td>
      <td className="table-cell">
        <span
          className={
            signal.price_change_pct >= 0 ? 'text-green-400' : 'text-red-400'
          }
        >
          {formatPct(signal.price_change_pct)}
        </span>
      </td>
      <td className="table-cell text-gray-400 text-xs">
        {formatTime(signal.signal_time)}
      </td>
    </tr>
  );
}

export default function RecentSignals() {
  const { signals, isLoading, error, mutate } = useSignals();

  const recent = signals.slice(0, 10);

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
      <div className="px-5 py-4 border-b border-gray-800 flex items-center justify-between">
        <h2 className="font-semibold text-white">Recent Signals</h2>
        <span className="text-xs text-gray-500">
          {signals.length} signal{signals.length !== 1 ? 's' : ''} today
        </span>
      </div>

      {error ? (
        <ErrorMessage retry={() => mutate()} />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-900/80">
              <tr>
                {['Symbol', 'Name', 'Signal', 'OR High / Low', 'Price', 'Change', 'Time'].map(
                  (h) => (
                    <th key={h} className="table-header text-left">
                      {h}
                    </th>
                  )
                )}
              </tr>
            </thead>
            <tbody>
              {isLoading
                ? Array.from({ length: 5 }).map((_, i) => (
                    <SkeletonRow key={i} />
                  ))
                : recent.length === 0
                ? (
                  <tr>
                    <td colSpan={7} className="table-cell text-center text-gray-500 py-10">
                      No BUY or SELL signals yet today.
                    </td>
                  </tr>
                )
                : recent.map((s) => (
                    <SignalRow key={`${s.symbol}-${s.signal_time}`} signal={s} />
                  ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
