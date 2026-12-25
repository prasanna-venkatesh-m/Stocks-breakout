'use client';

import { useState, useEffect, useCallback } from 'react';
import { Search, X } from 'lucide-react';
import DownloadButton from '@/components/ui/DownloadButton';
import type { FilterType } from '@/lib/types';
import clsx from 'clsx';

interface FilterBarProps {
  filter: FilterType;
  onFilterChange: (f: FilterType) => void;
  search: string;
  onSearchChange: (s: string) => void;
  totalCount: number;
}

const filters: FilterType[] = ['ALL', 'BUY', 'SELL', 'WAIT'];

const filterStyles: Record<FilterType, string> = {
  ALL: 'data-[active=true]:bg-blue-600 data-[active=true]:text-white data-[active=true]:border-blue-600',
  BUY: 'data-[active=true]:bg-green-700 data-[active=true]:text-white data-[active=true]:border-green-700',
  SELL: 'data-[active=true]:bg-red-700 data-[active=true]:text-white data-[active=true]:border-red-700',
  WAIT: 'data-[active=true]:bg-gray-600 data-[active=true]:text-white data-[active=true]:border-gray-600',
};

export default function FilterBar({
  filter,
  onFilterChange,
  search,
  onSearchChange,
  totalCount,
}: FilterBarProps) {
  const [localSearch, setLocalSearch] = useState(search);

  useEffect(() => {
    const timer = setTimeout(() => {
      onSearchChange(localSearch);
    }, 300);
    return () => clearTimeout(timer);
  }, [localSearch, onSearchChange]);

  const clearSearch = useCallback(() => {
    setLocalSearch('');
    onSearchChange('');
  }, [onSearchChange]);

  return (
    <div className="flex flex-col sm:flex-row gap-3 items-start sm:items-center justify-between">
      {/* Left: filters + count */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="flex items-center rounded-lg border border-gray-700 overflow-hidden">
          {filters.map((f) => (
            <button
              key={f}
              data-active={filter === f}
              onClick={() => onFilterChange(f)}
              className={clsx(
                'px-3 py-1.5 text-sm font-medium border-r last:border-r-0 border-gray-700 transition-colors text-gray-400 hover:text-gray-200',
                filterStyles[f]
              )}
            >
              {f}
            </button>
          ))}
        </div>
        <span className="text-sm text-gray-500">
          Showing{' '}
          <span className="text-gray-300 font-medium">
            {totalCount.toLocaleString('en-IN')}
          </span>{' '}
          stock{totalCount !== 1 ? 's' : ''}
        </span>
      </div>

      {/* Right: search + download */}
      <div className="flex items-center gap-3 w-full sm:w-auto">
        <div className="relative flex-1 sm:w-56">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-gray-500 pointer-events-none" />
          <input
            type="text"
            placeholder="Search symbol or name…"
            value={localSearch}
            onChange={(e) => setLocalSearch(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700 rounded-lg pl-8 pr-7 py-1.5 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
          />
          {localSearch && (
            <button
              onClick={clearSearch}
              className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
        <DownloadButton label="Export" />
      </div>
    </div>
  );
}
