import { useParams, Link } from 'react-router-dom';
import { useProjectDetail } from '@/hooks/useProjectDetail';
import { useProjectStatus } from '@/hooks/useProjectStatus';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { Button } from '@/components/ui/button';
import {
  Loader2,
  CheckCircle2,
  XCircle,
  Clock,
  Eye,
} from 'lucide-react';
import { AGENT_LABELS, AGENT_ORDER, AGENT_TO_FIELD } from '@/lib/types';

const statusBadge = (status: string) => {
  switch (status) {
    case 'completed':
      return (
        <Badge variant="success">
          <CheckCircle2 className="h-3 w-3 mr-1" /> Completed
        </Badge>
      );
    case 'running':
    case 'refining':
      return (
        <Badge variant="info">
          <Loader2 className="h-3 w-3 mr-1 animate-spin" /> {status}
        </Badge>
      );
    case 'failed':
      return (
        <Badge variant="destructive">
          <XCircle className="h-3 w-3 mr-1" /> Failed
        </Badge>
      );
    default:
      return (
        <Badge variant="warning">
          <Clock className="h-3 w-3 mr-1" /> {status}
        </Badge>
      );
  }
};

export default function MonitorPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { data: detail, isLoading: detailLoading } = useProjectDetail(projectId);
  const { data: status } = useProjectStatus(projectId);

  if (detailLoading) {
    return (
      <div className="space-y-8 p-6 max-w-5xl mx-auto">
        <Skeleton className="h-8 w-64" />
        <div className="grid gap-4 md:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-24 rounded-lg" />
          ))}
        </div>
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="text-center py-20">
        <p className="text-muted-foreground">Project not found.</p>
        <Button asChild variant="link" className="mt-2">
          <Link to="/">Back to Dashboard</Link>
        </Button>
      </div>
    );
  }

  const isActive = detail.status === 'running' || detail.status === 'pending' || detail.status === 'refining';

  return (
    <div className="space-y-10 p-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-headline-md text-foreground">
            Generation Monitor
          </h1>
          <p className="text-body-md text-muted-foreground mt-1 break-all font-mono">
            {detail.id}
          </p>
        </div>
        <div className="flex items-center gap-3">
          {statusBadge(detail.status)}
          {detail.status === 'completed' && (
            <Button asChild>
              <Link to={`/projects/${detail.id}`}>
                <Eye className="h-4 w-4 mr-1" /> View Results
              </Link>
            </Button>
          )}
        </div>
      </div>

      {/* Agent Pipeline */}
      <section className="grid gap-4 md:grid-cols-3">
        {AGENT_ORDER.map((agent) => {
          const label = AGENT_LABELS[agent];
          const field = AGENT_TO_FIELD[agent];
          const generated = detail[field] != null;

          return (
            <div
              key={agent}
              className="panel rounded-lg p-4 flex flex-col gap-3"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <span className={`w-2 h-2 rounded-full ${
                    generated ? 'bg-primary' :
                    isActive ? 'bg-primary animate-pulse' :
                    'bg-muted-foreground/30'
                  }`} />
                    <h4 className="text-sm font-medium text-foreground">
                    {label}
                  </h4>
                </div>
                <span className={`text-[11px] ${
                  generated ? 'text-primary' :
                  isActive ? 'text-primary' :
                  'text-muted-foreground'
                }`}>
                  {generated ? 'Complete' : isActive ? 'Running' : 'Pending'}
                </span>
              </div>
              <p className="text-xs text-muted-foreground leading-relaxed">
                {generated
                  ? `${label} has completed their work.`
                  : isActive
                    ? `${label} is working on their task...`
                    : `${label} is waiting to begin.`}
              </p>
              <div className="w-full bg-border/30 h-1 rounded-full overflow-hidden">
                <div
                  className={`bg-primary h-full transition-all duration-700 ${generated ? 'w-full' : isActive ? 'w-[45%]' : 'w-0'}`}
                />
              </div>
            </div>
          );
        })}
      </section>

      {/* Live Status Bar */}
      {isActive && (
        <div className="panel rounded p-4 flex items-center gap-3">
          <Loader2 className="h-5 w-5 animate-spin text-primary" />
          <p className="text-body-md text-muted-foreground">
            Generation in progress. Receiving live updates.
          </p>
        </div>
      )}

      {/* Artifacts Summary */}
      {detail.status === 'completed' && (
        <div className="panel rounded p-5">
          <h3 className="text-sm font-medium text-foreground mb-4">Artifacts Generated</h3>
          <div className="grid gap-3 sm:grid-cols-3">
            {[
              ['requirements', 'Requirements'],
              ['architecture', 'Architecture'],
              ['source_code', 'Source Code'],
              ['test_suite', 'Tests'],
              ['review_report', 'Review'],
              ['documentation', 'Documentation'],
            ].map(([key, label]) => (
              <div key={key} className="flex items-center gap-2 text-body-md">
                {detail[key as keyof typeof detail] != null ? (
                  <CheckCircle2 className="h-4 w-4 text-primary shrink-0" />
                ) : (
                  <Clock className="h-4 w-4 text-muted-foreground/50 shrink-0" />
                )}
                <span className={detail[key as keyof typeof detail] != null ? 'text-foreground' : 'text-muted-foreground'}>
                  {label}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Timestamps */}
      {status && (
        <div className="text-xs text-muted-foreground font-mono space-y-1 border-t border-border pt-4">
          <p>Created: {new Date(status.created_at).toLocaleString()}</p>
          <p>Updated: {new Date(status.updated_at).toLocaleString()}</p>
          {status.completed_at && (
            <p>Completed: {new Date(status.completed_at).toLocaleString()}</p>
          )}
        </div>
      )}
    </div>
  );
}
