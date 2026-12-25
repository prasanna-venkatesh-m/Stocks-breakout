'use client';

import { useState, useEffect } from 'react';
import { Eye, EyeOff, Send } from 'lucide-react';
import { useSettings } from '@/hooks/useSettings';
import api from '@/lib/api';
import LoadingSpinner from '@/components/ui/LoadingSpinner';

export default function TelegramSetup() {
  const { settings, isSaving, updateSettings } = useSettings();

  const [botToken, setBotToken] = useState('');
  const [chatId, setChatId] = useState('');
  const [showToken, setShowToken] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<{
    ok: boolean;
    msg: string;
  } | null>(null);

  useEffect(() => {
    if (settings) {
      setBotToken(settings.telegram_bot_token ?? '');
      setChatId(settings.telegram_chat_id ?? '');
    }
  }, [settings]);

  const handleSave = async () => {
    setTestResult(null);
    await updateSettings({
      telegram_bot_token: botToken.trim(),
      telegram_chat_id: chatId.trim(),
    });
  };

  const handleTest = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      await api.post('/telegram/test');
      setTestResult({ ok: true, msg: 'Test message sent successfully!' });
    } catch {
      setTestResult({ ok: false, msg: 'Failed to send test message. Check token and chat ID.' });
    } finally {
      setTesting(false);
    }
  };

  const handleToggle = async (key: 'enable_buy_notifications' | 'enable_sell_notifications') => {
    if (!settings) return;
    await updateSettings({ [key]: !settings[key] });
  };

  return (
    <div className="space-y-5">
      {/* Bot token */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">Bot Token</label>
        <div className="relative">
          <input
            type={showToken ? 'text' : 'password'}
            value={botToken}
            onChange={(e) => setBotToken(e.target.value)}
            placeholder="123456789:ABCdefGhIJKlmNoPQRsTUVwXYz"
            className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 pr-10 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
          />
          <button
            type="button"
            onClick={() => setShowToken((v) => !v)}
            className="absolute right-2.5 top-1/2 -translate-y-1/2 text-gray-500 hover:text-gray-300"
          >
            {showToken ? (
              <EyeOff className="h-4 w-4" />
            ) : (
              <Eye className="h-4 w-4" />
            )}
          </button>
        </div>
      </div>

      {/* Chat ID */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">Chat ID</label>
        <input
          type="text"
          value={chatId}
          onChange={(e) => setChatId(e.target.value)}
          placeholder="-1001234567890 or @yourchannel"
          className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
        />
      </div>

      {/* Action buttons */}
      <div className="flex flex-wrap gap-2">
        <button
          onClick={handleSave}
          disabled={isSaving}
          className="btn-primary text-sm disabled:opacity-50 flex items-center gap-1.5"
        >
          {isSaving && <LoadingSpinner size="sm" />}
          Save
        </button>
        <button
          onClick={handleTest}
          disabled={testing || !botToken || !chatId}
          className="btn-secondary text-sm disabled:opacity-50 flex items-center gap-1.5"
        >
          {testing ? <LoadingSpinner size="sm" /> : <Send className="h-3.5 w-3.5" />}
          Test Notification
        </button>
      </div>

      {testResult && (
        <p
          className={`text-xs ${testResult.ok ? 'text-green-400' : 'text-red-400'}`}
        >
          {testResult.msg}
        </p>
      )}

      {/* Toggles */}
      <div className="space-y-3 pt-2 border-t border-gray-800">
        <p className="text-sm font-medium text-gray-300">Alert Preferences</p>

        {(
          [
            {
              key: 'enable_buy_notifications' as const,
              label: 'Enable BUY alerts',
              color: 'green',
            },
            {
              key: 'enable_sell_notifications' as const,
              label: 'Enable SELL alerts',
              color: 'red',
            },
          ] as const
        ).map(({ key, label, color }) => (
          <div key={key} className="flex items-center justify-between">
            <span className="text-sm text-gray-400">{label}</span>
            <button
              role="switch"
              aria-checked={Boolean(settings?.[key])}
              onClick={() => handleToggle(key)}
              className={`relative w-10 h-5 rounded-full transition-colors ${
                settings?.[key]
                  ? color === 'green'
                    ? 'bg-green-600'
                    : 'bg-red-600'
                  : 'bg-gray-700'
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
    </div>
  );
}
