'use client';

import { useState } from 'react';
import { FileDown } from 'lucide-react';
import { stocksApi } from '@/lib/api';
import LoadingSpinner from '@/components/ui/LoadingSpinner';
import clsx from 'clsx';

interface DownloadButtonProps {
  className?: string;
  label?: string;
}

export default function DownloadButton({
  className,
  label = "Download Today's Excel",
}: DownloadButtonProps) {
  const [isDownloading, setIsDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleDownload = async () => {
    setIsDownloading(true);
    setError(null);
    try {
      const blob = await stocksApi.downloadToday();
      const url = window.URL.createObjectURL(new Blob([blob]));
      const link = document.createElement('a');
      link.href = url;
      const today = new Date().toISOString().split('T')[0];
      link.setAttribute('download', `nse-breakout-${today}.xlsx`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch {
      setError('Download failed. Please try again.');
    } finally {
      setIsDownloading(false);
    }
  };

  return (
    <div className="flex flex-col items-end gap-1">
      <button
        onClick={handleDownload}
        disabled={isDownloading}
        className={clsx(
          'flex items-center gap-2 btn-primary disabled:opacity-60 disabled:cursor-not-allowed',
          className
        )}
      >
        {isDownloading ? (
          <LoadingSpinner size="sm" />
        ) : (
          <FileDown className="h-4 w-4" />
        )}
        {isDownloading ? 'Downloading…' : label}
      </button>
      {error && <span className="text-xs text-red-400">{error}</span>}
    </div>
  );
}
