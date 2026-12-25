import clsx from 'clsx';

interface SignalBadgeProps {
  status: 'BUY' | 'SELL' | 'WAIT';
  size?: 'sm' | 'md';
}

const config = {
  BUY: {
    classes: 'bg-green-900/60 text-green-400 border border-green-700',
    symbol: '▲',
  },
  SELL: {
    classes: 'bg-red-900/60 text-red-400 border border-red-700',
    symbol: '▼',
  },
  WAIT: {
    classes: 'bg-gray-800 text-gray-400 border border-gray-700',
    symbol: '●',
  },
};

const sizeMap = {
  sm: 'text-xs px-2 py-0.5',
  md: 'text-sm px-2.5 py-1',
};

export default function SignalBadge({ status, size = 'sm' }: SignalBadgeProps) {
  const { classes, symbol } = config[status] ?? config['WAIT'];

  return (
    <span
      className={clsx(
        'inline-flex items-center gap-1 font-semibold rounded-full',
        classes,
        sizeMap[size]
      )}
    >
      <span>{symbol}</span>
      <span>{status}</span>
    </span>
  );
}
