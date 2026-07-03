import { useQuery } from '@tanstack/react-query';
import api from '@/lib/api';
import type { ExecutionLogsResponse } from '@/lib/types';

export function useExecutionLogs(projectId: string | undefined, limit = 50) {
  return useQuery({
    queryKey: ['project-logs', projectId, limit],
    queryFn: async () => {
      const { data } = await api.get<ExecutionLogsResponse>(
        `/projects/${projectId}/logs`,
        { params: { limit } }
      );
      return data;
    },
    enabled: !!projectId,
    refetchInterval: 15_000,
  });
}
