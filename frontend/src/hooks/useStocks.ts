import useSWR from 'swr';
import api from '@/lib/api';
import type { SignalOut } from '@/lib/types';

const fetcher = (url: string) => api.get(url).then((r) => r.data);

export function useStocks(filter?: string, search?: string) {
  const params = new URLSearchParams();
  if (filter && filter !== 'ALL') params.set('status', filter);
  if (search) params.set('search', search);

  const key = `/stocks?${params.toString()}`;

  const { data, error, isLoading, mutate } = useSWR<SignalOut[]>(key, fetcher, {
    refreshInterval: 30000,
    revalidateOnFocus: true,
  });

  return {
    stocks: data ?? [],
    error,
    isLoading,
    mutate,
  };
}
