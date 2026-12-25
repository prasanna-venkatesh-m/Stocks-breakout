'use client';

import { TrendingUp, ArrowUpCircle, ArrowDownCircle, Clock } from 'lucide-react';
import { useSummary } from '@/hooks/useSummary';
import clsx from 'clsx';

interface StatCardProps {
  label: string;
  value: number | string;
  icon: React.ReactNode;
  accentClass: string;
  iconBgClass: string;
  isLoading: boolean;
}

function StatCard({
  label,
  value,
  icon,
  accentClass,
  iconBgClass,
  isLoading,
}: StatCardProps) {
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 flex items-center gap-4">
      <div className={clsx('p-3 rounded-xl flex-shrink-0', iconBgClass)}>
        {icon}
      </div>
      <div className="min-w-0">
        {isLoading ? (
          <div className="h-8 w-16 bg-gray-800 rounded animate-pulse mb-1" />
        ) : (
          <p className={clsx('text-3xl font-bold leading-none', accentClass)}>
            {value}
          </p>
        )}
        <p className="text-sm text-gray-400 mt-1">{label}</p>
      </div>
    </div>
  );
}

export default function SummaryCards() {
  const { summary, isLoading } = useSummary();

  const cards = [
    {
      label: 'Total Stocks',
      value: summary?.total_stocks ?? 0,
      icon: <TrendingUp className="h-5 w-5 text-blue-400" />,
      accentClass: 'text-blue-400',
      iconBgClass: 'bg-blue-900/40',
    },
    {
      label: 'BUY Signals',
      value: summary?.buy_signals ?? 0,
      icon: <ArrowUpCircle className="h-5 w-5 text-green-400" />,
      accentClass: 'text-green-400',
      iconBgClass: 'bg-green-900/40',
    },
    {
      label: 'SELL Signals',
      value: summary?.sell_signals ?? 0,
      icon: <ArrowDownCircle className="h-5 w-5 text-red-400" />,
      accentClass: 'text-red-400',
      iconBgClass: 'bg-red-900/40',
    },
    {
      label: 'Waiting',
      value: summary?.wait_stocks ?? 0,
      icon: <Clock className="h-5 w-5 text-gray-400" />,
      accentClass: 'text-gray-300',
      iconBgClass: 'bg-gray-800',
    },
  ];

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
      {cards.map((card) => (
        <StatCard key={card.label} {...card} isLoading={isLoading} />
      ))}
    </div>
  );
}
