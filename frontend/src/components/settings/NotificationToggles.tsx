'use client';

import { useState, useEffect } from 'react';
import { useSettings } from '@/hooks/useSettings';
import LoadingSpinner from '@/components/ui/LoadingSpinner';

export default function NotificationToggles() {
  const { settings, isSaving, updateSettings } = useSettings();

  const [volumeMultiplier, setVolumeMultiplier] = useState(1.5);
  const [threshold, setThreshold] = useState(0.5);

  useEffect(() => {
    if (settings) {
      setVolumeMultiplier(settings.volume_multiplier ?? 1.5);
      setThreshold(settings.notification_threshold ?? 0.5);
    }
  }, [settings]);

  const handleSave = async () => {
    await updateSettings({
      volume_multiplier: volumeMultiplier,
      notification_threshold: threshold,
    });
  };

  const handleToggle = async (
    key: 'enable_buy_notifications' | 'enable_sell_notifications'
  ) => {
    if (!settings) return;
    await updateSettings({ [key]: !settings[key] });
  };

  return (
    <div className="space-y-5">
      {/* BUY / SELL toggles */}
      <div className="space-y-3">
        {(
          [
            {
              key: 'enable_buy_notifications' as const,
              label: 'BUY Notifications',
              description: 'Get alerted when a stock breaks above its opening range high.',
              activeColor: 'bg-green-600',
            },
            {
              key: 'enable_sell_notifications' as const,
              label: 'SELL Notifications',
              description: 'Get alerted when a stock breaks below its opening range low.',
              activeColor: 'bg-red-600',
            },
          ] as const
        ).map(({ key, label, description, activeColor }) => (
          <div
            key={key}
            className="flex items-start justify-between gap-4 p-3 bg-gray-800/50 rounded-lg"
          >
            <div>
              <p className="text-sm font-medium text-gray-200">{label}</p>
              <p className="text-xs text-gray-500 mt-0.5">{description}</p>
            </div>
            <button
              role="switch"
              aria-checked={Boolean(settings?.[key])}
              onClick={() => handleToggle(key)}
              disabled={isSaving}
              className={`flex-shrink-0 relative w-10 h-5 rounded-full transition-colors disabled:opacity-60 ${
                settings?.[key] ? activeColor : 'bg-gray-700'
              }`}
            >
              <span
                className={`absolute top-0.5 left-0.5 h-4 w-4 rounded-full bg-white shadow transition-transform ${
                  settings?.[key] ? 'translate-x-5' : 'translate-x-0'
                }`}
              />
            </button>
          </div>
        ))}
      </div>

      {/* Volume multiplier */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <label className="text-sm text-gray-400">
            Volume Multiplier
          </label>
          <span className="text-sm font-mono text-gray-200">
            {volumeMultiplier.toFixed(1)}×
          </span>
        </div>
        <input
          type="range"
          min={1.0}
          max={5.0}
          step={0.1}
          value={volumeMultiplier}
          onChange={(e) => setVolumeMultiplier(parseFloat(e.target.value))}
          className="w-full accent-blue-500 cursor-pointer"
        />
        <p className="text-xs text-gray-500">
          Signals only fire when volume exceeds{' '}
          <span className="text-gray-400">{volumeMultiplier.toFixed(1)}×</span>{' '}
          the average daily volume.
        </p>
      </div>

      {/* Threshold */}
      <div className="space-y-1">
        <label className="block text-sm text-gray-400">
          Breakout Threshold (%)
        </label>
        <input
          type="number"
          min={0}
          max={5}
          step={0.1}
          value={threshold}
          onChange={(e) => setThreshold(parseFloat(e.target.value) || 0)}
          className="w-32 bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
        />
        <p className="text-xs text-gray-500">
          Minimum % move beyond the opening range before a signal fires.
        </p>
      </div>

      <button
        onClick={handleSave}
        disabled={isSaving}
        className="btn-primary text-sm disabled:opacity-50 flex items-center gap-1.5"
      >
        {isSaving && <LoadingSpinner size="sm" />}
        Save Settings
      </button>
    </div>
  );
}
