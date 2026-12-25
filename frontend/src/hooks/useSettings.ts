import useSWR from 'swr';
import { useState } from 'react';
import api from '@/lib/api';
import { settingsApi } from '@/lib/api';
import type { AppSettings } from '@/lib/types';

const fetcher = (url: string) => api.get(url).then((r) => r.data);

export function useSettings() {
  const { data, error, isLoading, mutate } = useSWR<AppSettings>(
    '/settings',
    fetcher,
    { revalidateOnFocus: false }
  );

  const [isSaving, setIsSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  const updateSettings = async (updates: Partial<AppSettings>) => {
    setIsSaving(true);
    setSaveError(null);
    try {
      const updated = await settingsApi.updateSettings(updates);
      await mutate(updated, false);
      return true;
    } catch (err: unknown) {
      const msg =
        err instanceof Error ? err.message : 'Failed to save settings';
      setSaveError(msg);
      return false;
    } finally {
      setIsSaving(false);
    }
  };

  return {
    settings: data ?? null,
    error,
    isLoading,
    isSaving,
    saveError,
    updateSettings,
    mutate,
  };
}
