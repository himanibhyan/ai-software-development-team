import { useQuery } from '@tanstack/react-query';
import api from '@/lib/api';
import type { ProjectExecutionsResponse } from '@/lib/types';

export function useProjectExecutions(projectId: string | undefined) {
  return useQuery({
    queryKey: ['project-executions', projectId],
    queryFn: async () => {
      const { data } = await api.get<ProjectExecutionsResponse>(
        `/projects/${projectId}/executions`
      );
      return data;
    },
    enabled: !!projectId,
    refetchInterval: 30_000,
  });
}
