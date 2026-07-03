import { useParams, Link } from 'react-router-dom';
import { useProjectDetail } from '@/hooks/useProjectDetail';
import { useProjectStatus } from '@/hooks/useProjectStatus';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { Button } from '@/components/ui/button';
import {
  Loader2,
  CheckCircle2,
  XCircle,
  Clock,
  Eye,
  Sparkles,
} from 'lucide-react';
import { AGENT_LABELS, AGENT_ORDER, AGENT_TO_FIELD } from '@/lib/types';

const AGENT_CARD_CONFIG: Record<string, { border: string; iconColor: string; bgBar: string }> = {
  requirements: { border: 'border-l-primary', iconColor: 'text-primary', bgBar: 'bg-primary' },
  architect: { border: 'border-l-tertiary', iconColor: 'text-tertiary', bgBar: 'bg-tertiary' },
  developer: { border: 'border-l-secondary', iconColor: 'text-secondary', bgBar: 'bg-secondary' },
  code_review: { border: 'border-l-outline', iconColor: 'text-outline', bgBar: 'bg-outline' },
  tester: { border: 'border-l-primary-container', iconColor: 'text-primary-container', bgBar: 'bg-primary-container' },
  documentation: { border: 'border-l-secondary-container', iconColor: 'text-secondary-container', bgBar: 'bg-secondary-container' },
};

const AGENT_ICONS: Record<string, React.ReactNode> = {
  requirements: <Sparkles className="h-4 w-4" />,
  architect: <Sparkles className="h-4 w-4" />,
  developer: <Sparkles className="h-4 w-4" />,
  code_review: <Sparkles className="h-4 w-4" />,
  tester: <Sparkles className="h-4 w-4" />,
  documentation: <Sparkles className="h-4 w-4" />,
};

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
      <div className="space-y-6 p-6">
        <Skeleton className="h-8 w-64 bg-surface-container-high" />
        <div className="grid gap-4 md:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-28 rounded-xl bg-surface-container-high" />
          ))}
        </div>
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="text-center py-20">
        <p className="text-on-surface-variant">Project not found.</p>
        <Button asChild variant="link" className="mt-2">
          <Link to="/">Back to Dashboard</Link>
        </Button>
      </div>
    );
  }

  const isActive = detail.status === 'running' || detail.status === 'pending' || detail.status === 'refining';

  return (
    <div className="space-y-8 p-6 max-w-4xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-headline-md font-bold text-on-surface">
            Generation Monitor
          </h1>
          <p className="text-body-sm text-on-surface-variant mt-1 break-all font-mono">
            {detail.id}
          </p>
        </div>
        <div className="flex items-center gap-3">
          {statusBadge(detail.status)}
          {detail.status === 'completed' && (
            <Button asChild variant="gradient">
              <Link to={`/projects/${detail.id}`}>
                <Eye className="h-4 w-4 mr-1" /> View Results
              </Link>
            </Button>
          )}
        </div>
      </div>

      {/* Agent Pipeline Cards */}
      <section className="grid gap-4 md:grid-cols-3">
        {AGENT_ORDER.map((agent) => {
          const cfg = AGENT_CARD_CONFIG[agent];
          const label = AGENT_LABELS[agent];
          const field = AGENT_TO_FIELD[agent];
          const generated = detail[field] != null;

          return (
            <div
              key={agent}
              className={`glass-panel p-3 rounded-lg ${cfg.border} flex flex-col gap-2`}
            >
              <div className="flex justify-between items-start">
                <span className={cfg.iconColor}>{AGENT_ICONS[agent]}</span>
                {generated ? (
                  <span className="text-[10px] text-tertiary uppercase font-bold tracking-tighter flex items-center gap-1">
                    <CheckCircle2 className="h-3 w-3" /> Done
                  </span>
                ) : isActive ? (
                  <div className="status-pulse pl-4 text-[10px] text-tertiary uppercase font-bold tracking-tighter">
                    Active
                  </div>
                ) : (
                  <span className="text-[10px] text-outline-variant uppercase font-bold tracking-tighter">
                    Standby
                  </span>
                )}
              </div>
              <div className="mt-1">
                <h4 className="text-[14px] font-semibold text-on-surface">
                  {label.split(' ')[0]}
                </h4>
                <p className="text-[11px] text-on-surface-variant truncate">
                  {generated ? 'completed' : isActive ? 'in progress...' : 'pending'}
                </p>
              </div>
              <div className="w-full bg-surface-container-high h-1 rounded-full mt-1 overflow-hidden">
                <div
                  className={`${cfg.bgBar} h-full transition-all duration-1000 ${generated ? 'w-full' : isActive ? 'w-[45%]' : 'w-0'}`}
                />
              </div>
            </div>
          );
        })}
      </section>

      {/* Live Status Bar */}
      {isActive && (
        <div className="glass-panel rounded-lg p-4 flex items-center gap-3">
          <Loader2 className="h-5 w-5 animate-spin text-primary" />
          <p className="text-body-sm text-on-surface-variant">
            Generation in progress. Receiving live updates.
          </p>
        </div>
      )}

      {/* Artifacts Summary */}
      {detail.status === 'completed' && (
        <Card glass>
          <CardHeader>
            <CardTitle>Artifacts Generated</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid gap-3 sm:grid-cols-3">
              {[
                ['requirements', 'Requirements'],
                ['architecture', 'Architecture'],
                ['source_code', 'Source Code'],
                ['test_suite', 'Tests'],
                ['review_report', 'Review'],
                ['documentation', 'Documentation'],
              ].map(([key, label]) => (
                <div key={key} className="flex items-center gap-2 text-body-sm">
                  {detail[key as keyof typeof detail] != null ? (
                    <CheckCircle2 className="h-4 w-4 text-tertiary" />
                  ) : (
                    <Clock className="h-4 w-4 text-on-surface-variant" />
                  )}
                  <span className="text-on-surface">{label}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Timestamps */}
      {status && (
        <div className="text-code-label text-on-surface-variant font-mono space-y-1 border-t border-outline-variant pt-4">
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
