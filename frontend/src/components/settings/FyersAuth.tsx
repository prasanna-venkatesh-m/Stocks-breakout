'use client';

import { useState } from 'react';
import { Eye, EyeOff, ExternalLink, CheckCircle, XCircle } from 'lucide-react';
import { settingsApi } from '@/lib/api';
import { useSettings } from '@/hooks/useSettings';
import LoadingSpinner from '@/components/ui/LoadingSpinner';

export default function FyersAuth() {
  const { settings, isSaving, updateSettings } = useSettings();
  const [clientId, setClientId] = useState('');
  const [showId, setShowId] = useState(false);
  const [urlLoading, setUrlLoading] = useState(false);
  const [urlError, setUrlError] = useState<string | null>(null);

  const isConnected = Boolean(settings?.fyers_client_id);

  const handleSave = async () => {
    if (!clientId.trim()) return;
    await updateSettings({ fyers_client_id: clientId.trim() });
    setClientId('');
  };

  const handleGetAuthUrl = async () => {
    setUrlLoading(true);
    setUrlError(null);
    try {
      const { url } = await settingsApi.getFyersAuthUrl();
      window.open(url, '_blank', 'noopener,noreferrer');
    } catch {
      setUrlError('Could not fetch auth URL. Ensure Client ID is saved first.');
    } finally {
      setUrlLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        {isConnected ? (
          <>
            <CheckCircle className="h-4 w-4 text-green-400" />
            <span className="text-sm text-green-400">
              Connected — Client ID: {settings?.fyers_client_id}
            </span>
          </>
        ) : (
          <>
            <XCircle className="h-4 w-4 text-red-400" />
            <span className="text-sm text-red-400">Not connected</span>
          </>
        )}
      </div>

      <div className="space-y-3">
        <div>
          <label className="block text-sm text-gray-400 mb-1">
            Fyers Client ID
          </label>
          <div className="relative">
            <input
              type={showId ? 'text' : 'password'}
              value={clientId}
              onChange={(e) => setClientId(e.target.value)}
              placeholder={
                isConnected
                  ? 'Enter new Client ID to update…'
                  : 'e.g. ABCDE12345-100'
              }
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 pr-10 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
            />
            <button
              type="button"
              onClick={() => setShowId((v) => !v)}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300"
            >
              {showId ? (
                <EyeOff className="h-4 w-4" />
              ) : (
                <Eye className="h-4 w-4" />
              )}
            </button>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            onClick={handleSave}
            disabled={!clientId.trim() || isSaving}
            className="btn-primary text-sm disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1.5"
          >
            {isSaving && <LoadingSpinner size="sm" />}
            Save Client ID
          </button>

          <button
            onClick={handleGetAuthUrl}
            disabled={urlLoading || !isConnected}
            className="btn-secondary text-sm disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1.5"
            title={!isConnected ? 'Save Client ID first' : 'Get OAuth URL'}
          >
            {urlLoading ? (
              <LoadingSpinner size="sm" />
            ) : (
              <ExternalLink className="h-3.5 w-3.5" />
            )}
            Get OAuth URL
          </button>
        </div>

        {urlError && <p className="text-xs text-red-400">{urlError}</p>}

        <p className="text-xs text-gray-500">
          Save your Client ID first, then click &quot;Get OAuth URL&quot; to open the
          Fyers authorization page in a new tab. Paste the returned auth code
          back into your backend configuration.
        </p>
      </div>
    </div>
  );
}
