import useSWR from 'swr';
import api from '@/lib/api';
import type { SignalOut } from '@/lib/types';

const fetcher = (url: string) => api.get(url).then((r) => r.data);

export function useSignals() {
  const { data, error, isLoading, mutate } = useSWR<SignalOut[]>(
    '/signals/today',
    fetcher,
    {
      refreshInterval: 30000,
      revalidateOnFocus: true,
    }
  );

  const signals = (data ?? []).filter(
    (s) => s.status === 'BUY' || s.status === 'SELL'
  );

  return {
    signals,
    allSignals: data ?? [],
    error,
    isLoading,
    mutate,
  };
}
