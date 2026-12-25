import useSWR from 'swr';
import api from '@/lib/api';
import type { DashboardSummary } from '@/lib/types';

const fetcher = (url: string) => api.get(url).then((r) => r.data);

export function useSummary() {
  const { data, error, isLoading, mutate } = useSWR<DashboardSummary>(
    '/stocks/summary',
    fetcher,
    {
      refreshInterval: 15000,
      revalidateOnFocus: true,
    }
  );

  return {
    summary: data ?? null,
    error,
    isLoading,
    mutate,
  };
}
