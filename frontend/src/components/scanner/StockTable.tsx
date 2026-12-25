'use client';

import { useMemo } from 'react';
import StockRow from '@/components/scanner/StockRow';
import ErrorMessage from '@/components/ui/ErrorMessage';
import type { SignalOut, FilterType } from '@/lib/types';

interface StockTableProps {
  stocks: SignalOut[];
  isLoading: boolean;
  error: unknown;
  onRetry: () => void;
}

const STATUS_ORDER: Record<string, number> = { BUY: 0, SELL: 1, WAIT: 2 };

function SkeletonRow({ cols }: { cols: number }) {
  return (
    <tr className="border-t border-gray-800">
      {Array.from({ length: cols }).map((_, i) => (
        <td key={i} className="table-cell">
          <div className="h-4 bg-gray-800 rounded animate-pulse" style={{ width: `${60 + (i * 17) % 40}%` }} />
        </td>
      ))}
    </tr>
  );
}

const COLUMNS = [
  { label: 'Symbol', align: 'left' },
  { label: 'Name', align: 'left' },
  { label: 'OR High', align: 'right' },
  { label: 'OR Low', align: 'right' },
  { label: 'Current Price', align: 'right' },
  { label: 'Change %', align: 'right' },
  { label: 'Dist from High', align: 'right' },
  { label: 'Dist from Low', align: 'right' },
  { label: 'Status', align: 'left' },
  { label: 'Signal Time', align: 'left' },
];

export default function StockTable({
  stocks,
  isLoading,
  error,
  onRetry,
}: StockTableProps) {
  const sorted = useMemo(() => {
    return [...stocks].sort(
      (a, b) =>
        (STATUS_ORDER[a.status] ?? 3) - (STATUS_ORDER[b.status] ?? 3)
    );
  }, [stocks]);

  if (error) {
    return <ErrorMessage retry={onRetry} />;
  }

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[900px]">
          <thead className="bg-gray-900 sticky top-0 z-10 shadow-sm">
            <tr className="border-b border-gray-800">
              {COLUMNS.map((col) => (
                <th
                  key={col.label}
                  className={`table-header ${col.align === 'right' ? 'text-right' : 'text-left'}`}
                >
                  {col.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {isLoading ? (
              Array.from({ length: 12 }).map((_, i) => (
                <SkeletonRow key={i} cols={COLUMNS.length} />
              ))
            ) : sorted.length === 0 ? (
              <tr>
                <td
                  colSpan={COLUMNS.length}
                  className="table-cell text-center text-gray-500 py-16"
                >
                  No stocks match the current filter.
                </td>
              </tr>
            ) : (
              sorted.map((stock) => (
                <StockRow key={stock.symbol} stock={stock} />
              ))
            )}
          </tbody>
        </table>
      </div>

      {!isLoading && sorted.length > 0 && (
        <div className="px-4 py-2.5 border-t border-gray-800 text-xs text-gray-500">
          {sorted.length.toLocaleString('en-IN')} row
          {sorted.length !== 1 ? 's' : ''}
        </div>
      )}
    </div>
  );
}
