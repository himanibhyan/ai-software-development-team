import { useQuery } from '@tanstack/react-query';
import api from '@/lib/api';
import type { MetricsResponse } from '@/lib/types';

export function useMetrics() {
  return useQuery({
    queryKey: ['metrics'],
    queryFn: async () => {
      const { data } = await api.get<MetricsResponse>('/metrics');
      return data;
    },
    refetchInterval: 60_000,
  });
}
