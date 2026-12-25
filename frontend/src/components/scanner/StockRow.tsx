import SignalBadge from '@/components/scanner/SignalBadge';
import { formatPrice, formatPct, formatTime } from '@/utils/formatters';
import type { SignalOut } from '@/lib/types';
import clsx from 'clsx';

interface StockRowProps {
  stock: SignalOut;
}

export default function StockRow({ stock }: StockRowProps) {
  const rowBg =
    stock.status === 'BUY'
      ? 'bg-green-950/40'
      : stock.status === 'SELL'
      ? 'bg-red-950/40'
      : '';

  return (
    <tr
      className={clsx(
        'border-t border-gray-800 hover:bg-gray-800/50 transition-colors',
        rowBg
      )}
    >
      <td className="table-cell font-mono font-semibold text-white whitespace-nowrap">
        {stock.symbol}
      </td>
      <td className="table-cell text-gray-300 max-w-[180px] truncate">
        {stock.name}
      </td>
      <td className="table-cell text-right text-green-400 whitespace-nowrap">
        {formatPrice(stock.opening_high)}
      </td>
      <td className="table-cell text-right text-red-400 whitespace-nowrap">
        {formatPrice(stock.opening_low)}
      </td>
      <td className="table-cell text-right text-gray-200 whitespace-nowrap">
        {formatPrice(stock.current_price)}
      </td>
      <td className="table-cell text-right whitespace-nowrap">
        <span
          className={
            stock.price_change_pct >= 0 ? 'text-green-400' : 'text-red-400'
          }
        >
          {formatPct(stock.price_change_pct)}
        </span>
      </td>
      <td className="table-cell text-right whitespace-nowrap">
        <span
          className={
            stock.pct_from_high <= 0 ? 'text-green-400' : 'text-gray-400'
          }
        >
          {formatPct(stock.pct_from_high)}
        </span>
      </td>
      <td className="table-cell text-right whitespace-nowrap">
        <span
          className={
            stock.pct_from_low >= 0 ? 'text-blue-400' : 'text-gray-400'
          }
        >
          {formatPct(stock.pct_from_low)}
        </span>
      </td>
      <td className="table-cell">
        <SignalBadge status={stock.status} />
      </td>
      <td className="table-cell text-gray-400 text-xs whitespace-nowrap">
        {formatTime(stock.signal_time)}
      </td>
    </tr>
  );
}
