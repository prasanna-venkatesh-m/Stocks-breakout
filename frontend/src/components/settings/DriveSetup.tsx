'use client';

import { useState } from 'react';
import { HardDrive, CheckCircle, XCircle, RefreshCw } from 'lucide-react';
import { settingsApi } from '@/lib/api';
import LoadingSpinner from '@/components/ui/LoadingSpinner';
import { formatDateTime } from '@/utils/formatters';

interface DriveStatus {
  connected: boolean;
  email?: string;
  folder?: string;
  last_file?: string;
  last_saved?: string;
}

export default function DriveSetup() {
  const [status, setStatus] = useState<DriveStatus | null>(null);
  const [loading, setLoading] = useState(false);
  const [connectLoading, setConnectLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchStatus = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await settingsApi.getDriveStatus();
      setStatus(data as DriveStatus);
    } catch {
      setError('Could not fetch Drive status.');
    } finally {
      setLoading(false);
    }
  };

  const handleConnect = async () => {
    setConnectLoading(true);
    setError(null);
    try {
      // Trigger OAuth flow — backend should return a redirect URL
      const response = await fetch('/api/drive/connect');
      const data = await response.json();
      if (data.url) {
        window.open(data.url as string, '_blank', 'noopener,noreferrer');
      } else {
        setError('No auth URL returned from server.');
      }
    } catch {
      setError('Failed to initiate Google Drive connection.');
    } finally {
      setConnectLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Status display */}
      {status === null ? (
        <p className="text-sm text-gray-500">
          Click &quot;Check Status&quot; to see current Drive connection.
        </p>
      ) : status.connected ? (
        <div className="bg-green-900/20 border border-green-800/50 rounded-lg p-4 space-y-2">
          <div className="flex items-center gap-2">
            <CheckCircle className="h-4 w-4 text-green-400" />
            <span className="text-sm text-green-400 font-medium">Connected</span>
          </div>
          {status.email && (
            <p className="text-sm text-gray-400">
              Account: <span className="text-gray-200">{status.email}</span>
            </p>
          )}
          {status.folder && (
            <p className="text-sm text-gray-400">
              Folder:{' '}
              <span className="text-gray-200 font-mono">{status.folder}</span>
            </p>
          )}
          {status.last_file && (
            <p className="text-sm text-gray-400">
              Last file:{' '}
              <span className="text-gray-200">{status.last_file}</span>
              {status.last_saved && (
                <span className="text-gray-500">
                  {' '}
                  ({formatDateTime(status.last_saved)})
                </span>
              )}
            </p>
          )}
        </div>
      ) : (
        <div className="flex items-center gap-2 text-red-400">
          <XCircle className="h-4 w-4" />
          <span className="text-sm">Not connected to Google Drive</span>
        </div>
      )}

      {error && <p className="text-xs text-red-400">{error}</p>}

      <div className="flex flex-wrap gap-2">
        <button
          onClick={handleConnect}
          disabled={connectLoading}
          className="btn-primary text-sm disabled:opacity-50 flex items-center gap-1.5"
        >
          {connectLoading ? (
            <LoadingSpinner size="sm" />
          ) : (
            <HardDrive className="h-3.5 w-3.5" />
          )}
          Connect Google Drive
        </button>

        <button
          onClick={fetchStatus}
          disabled={loading}
          className="btn-secondary text-sm disabled:opacity-50 flex items-center gap-1.5"
        >
          {loading ? (
            <LoadingSpinner size="sm" />
          ) : (
            <RefreshCw className="h-3.5 w-3.5" />
          )}
          Check Status
        </button>
      </div>

      <p className="text-xs text-gray-500">
        When connected, today&apos;s scanner results are automatically saved to the{' '}
        <span className="font-mono text-gray-400">NSE STOCK MARKET DATA</span>{' '}
        folder in your Google Drive.
      </p>
    </div>
  );
}
