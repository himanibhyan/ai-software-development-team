import { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useCreateProject } from '@/hooks/useCreateProject';
import { useProjects } from '@/hooks/useProjects';
import { useProjectDetail } from '@/hooks/useProjectDetail';
import { useProjectExecutions } from '@/hooks/useProjectExecutions';
import { useExecutionLogs } from '@/hooks/useExecutionLogs';
import { useMetrics } from '@/hooks/useMetrics';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { Sparkles, Loader2, CheckCircle2, Eye, History, Clock, XCircle, AlertCircle, FileText, Activity, BarChart3, ListChecks, Terminal } from 'lucide-react';
import { AGENT_TO_FIELD, AGENT_WORKFLOW_LABELS } from '@/lib/types';
import type { AgentExecution, ExecutionLogEntry } from '@/lib/types';

const AGENT_CARD_CONFIG: Record<string, { border: string; iconColor: string; bgBar: string }> = {
  requirements: { border: 'border-l-primary', iconColor: 'text-primary', bgBar: 'bg-primary' },
  architect: { border: 'border-l-tertiary', iconColor: 'text-tertiary', bgBar: 'bg-tertiary' },
  developer: { border: 'border-l-secondary', iconColor: 'text-secondary', bgBar: 'bg-secondary' },
  code_review: { border: 'border-l-outline', iconColor: 'text-outline', bgBar: 'bg-outline' },
  tester: { border: 'border-l-primary-container', iconColor: 'text-primary-container', bgBar: 'bg-primary-container' },
  documentation: { border: 'border-l-secondary-container', iconColor: 'text-secondary-container', bgBar: 'bg-secondary-container' },
};

const AGENT_ORDER_DISPLAY = [
  'requirements',
  'architect',
  'developer',
  'code_review',
  'tester',
  'documentation',
];

function statusBadge(status: string) {
  switch (status) {
    case 'completed':
      return <Badge variant="success"><CheckCircle2 className="h-3 w-3 mr-1" /> Completed</Badge>;
    case 'running':
    case 'refining':
      return <Badge variant="info"><Loader2 className="h-3 w-3 mr-1 animate-spin" /> {status}</Badge>;
    case 'failed':
      return <Badge variant="destructive"><XCircle className="h-3 w-3 mr-1" /> Failed</Badge>;
    default:
      return <Badge variant="warning"><Clock className="h-3 w-3 mr-1" /> {status}</Badge>;
  }
}

function formatDuration(ms: number): string {
  if (ms <= 0) return '—';
  if (ms < 1000) return `${ms}ms`;
  if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
  const minutes = Math.floor(ms / 60000);
  const seconds = Math.round((ms % 60000) / 1000);
  return `${minutes}m ${seconds}s`;
}

function formatTime(iso: string | null | undefined): string {
  if (!iso) return '—';
  return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

function agentStatusIcon(status: string) {
  switch (status) {
    case 'completed':
      return <CheckCircle2 className="h-4 w-4 text-tertiary" />;
    case 'running':
      return <Loader2 className="h-4 w-4 text-primary animate-spin" />;
    case 'failed':
      return <XCircle className="h-4 w-4 text-error" />;
    default:
      return <Clock className="h-4 w-4 text-outline-variant" />;
  }
}

export default function DashboardPage() {
  const [idea, setIdea] = useState('');
  const [constraintsText, setConstraintsText] = useState('');
  const navigate = useNavigate();
  const mutation = useCreateProject();

  const { data: metrics, isLoading: metricsLoading } = useMetrics();
  const { data: projectsData } = useProjects({ page: 1, pageSize: 5 });

  const latestProject = projectsData?.items?.[0];
  const { data: detail, isLoading: detailLoading } = useProjectDetail(latestProject?.id);
  const { data: executionsData, isLoading: executionsLoading } = useProjectExecutions(latestProject?.id);
  const { data: logsData, isLoading: logsLoading } = useExecutionLogs(latestProject?.id, 30);

  useEffect(() => {
    if (mutation.data) {
      const timer = setTimeout(() => {
        navigate(`/projects/${mutation.data.project_id}/monitor`);
      }, 1500);
      return () => clearTimeout(timer);
    }
  }, [mutation.data, navigate]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!idea.trim()) return;

    let constraints: Record<string, unknown> | undefined;
    if (constraintsText.trim()) {
      try {
        constraints = JSON.parse(constraintsText.trim());
      } catch {
        return;
      }
    }

    mutation.mutate({ idea: idea.trim(), constraints });
  };

  const detailActive = detail?.status === 'running' || detail?.status === 'pending' || detail?.status === 'refining';

  const hasExecutions = executionsData && executionsData.executions.length > 0;
  const execByAgent: Record<string, AgentExecution> = {};
  if (hasExecutions) {
    for (const ex of executionsData.executions) {
      execByAgent[ex.agent_type] = ex;
    }
  }

  const hasLogs = logsData && logsData.entries.length > 0;

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-headline-md font-bold text-on-surface">Dashboard</h1>
          <p className="text-body-sm text-on-surface-variant">
            AI Software Development Team
          </p>
        </div>
        <Button variant="outline" asChild>
          <Link to="/history">
            <History className="h-4 w-4 mr-1" /> All Projects
          </Link>
        </Button>
      </div>

      {/* Metrics Cards */}
      <section className="space-y-3">
        <h2 className="text-headline-sm text-on-surface flex items-center gap-2">
          <BarChart3 className="h-5 w-5 text-primary" /> Project Metrics
        </h2>
        {metricsLoading ? (
          <div className="grid grid-cols-6 gap-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-20 rounded-xl bg-surface-container-high" />
            ))}
          </div>
        ) : metrics ? (
          <div className="grid grid-cols-6 gap-3">
            <div className="glass-panel rounded-xl p-3 flex flex-col gap-1">
              <span className="text-code-label text-outline-variant uppercase font-mono">Total Projects</span>
              <span className="text-headline-md font-bold text-on-surface">{metrics.total_projects}</span>
            </div>
            <div className="glass-panel rounded-xl p-3 flex flex-col gap-1 border-l-2 border-l-tertiary">
              <span className="text-code-label text-outline-variant uppercase font-mono">Completed</span>
              <span className="text-headline-md font-bold text-tertiary">{metrics.completed_projects}</span>
            </div>
            <div className="glass-panel rounded-xl p-3 flex flex-col gap-1 border-l-2 border-l-error">
              <span className="text-code-label text-outline-variant uppercase font-mono">Failed</span>
              <span className="text-headline-md font-bold text-error">{metrics.failed_projects}</span>
            </div>
            <div className="glass-panel rounded-xl p-3 flex flex-col gap-1 border-l-2 border-l-primary">
              <span className="text-code-label text-outline-variant uppercase font-mono">Running</span>
              <span className="text-headline-md font-bold text-primary">{metrics.running_projects}</span>
            </div>
            <div className="glass-panel rounded-xl p-3 flex flex-col gap-1">
              <span className="text-code-label text-outline-variant uppercase font-mono">Artifacts</span>
              <span className="text-headline-md font-bold text-on-surface">{metrics.total_artifacts}</span>
            </div>
            <div className="glass-panel rounded-xl p-3 flex flex-col gap-1">
              <span className="text-code-label text-outline-variant uppercase font-mono">Avg Gen Time</span>
              <span className="text-headline-md font-bold text-on-surface">
                {metrics.average_generation_time_seconds > 0
                  ? formatDuration(metrics.average_generation_time_seconds * 1000)
                  : '—'}
              </span>
            </div>
          </div>
        ) : (
          <div className="glass-panel rounded-xl p-6 text-center text-on-surface-variant">
            No data available yet.
          </div>
        )}
      </section>

      {/* Workflow Stages — from latest project */}
      {detailLoading ? (
        <section>
          <Skeleton className="h-6 w-64 mb-3 bg-surface-container-high" />
          <div className="grid grid-cols-6 gap-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-32 rounded-xl bg-surface-container-high" />
            ))}
          </div>
        </section>
      ) : detail ? (
        <section>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-headline-sm text-on-surface flex items-center gap-2">
              <Activity className="h-5 w-5 text-primary" />
              <span className="truncate max-w-[300px]">
                {detail.idea.length > 50 ? detail.idea.slice(0, 50) + '...' : detail.idea}
              </span>
              {statusBadge(detail.status)}
            </h2>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" asChild>
                <Link to={`/projects/${detail.id}`}>
                  <Eye className="h-3 w-3 mr-1" /> Results
                </Link>
              </Button>
              <Button variant="gradient" size="sm" asChild>
                <Link to={`/projects/${detail.id}/monitor`}>
                  <Loader2 className="h-3 w-3 mr-1" /> Monitor
                </Link>
              </Button>
            </div>
          </div>
          <div className="grid grid-cols-6 gap-3">
            {AGENT_ORDER_DISPLAY.map((agent) => {
              const cfg = AGENT_CARD_CONFIG[agent];
              const label = AGENT_WORKFLOW_LABELS[agent];
              const field = AGENT_TO_FIELD[agent as keyof typeof AGENT_TO_FIELD];
              const generated = detail[field] != null;
              const exec = execByAgent[agent];

              const execStatus = exec?.status ?? (generated ? 'completed' : detailActive ? 'running' : 'pending');
              const startTime = exec?.started_at ?? null;
              const completionTime = exec?.completed_at ?? null;
              const errorCount = exec?.error_count ?? 0;
              const durationMs = exec?.duration_ms ?? 0;

              return (
                <div
                  key={agent}
                  className={`glass-panel p-3 rounded-lg ${cfg.border} flex flex-col gap-2 min-h-[140px]`}
                >
                  <div className="flex justify-between items-start">
                    <Sparkles className={`h-4 w-4 ${cfg.iconColor}`} />
                    <span className="flex items-center gap-1">
                      {agentStatusIcon(execStatus)}
                      <span className={`text-[10px] uppercase font-bold tracking-tighter ${
                        execStatus === 'completed' ? 'text-tertiary' :
                        execStatus === 'running' ? 'text-primary' :
                        execStatus === 'failed' ? 'text-error' :
                        'text-outline-variant'
                      }`}>
                        {execStatus}
                      </span>
                    </span>
                  </div>
                  <div className="mt-auto">
                    <h4 className="text-[14px] font-semibold text-on-surface">
                      {label}
                    </h4>
                    <p className="text-[11px] text-on-surface-variant truncate font-mono mt-0.5">
                      {agent}
                    </p>
                  </div>
                  <div className="w-full bg-surface-container-high h-1 rounded-full overflow-hidden">
                    <div
                      className={`${cfg.bgBar} h-full transition-all duration-1000 ${generated ? 'w-full' : detailActive ? 'w-[45%] animate-pulse' : 'w-0'}`}
                    />
                  </div>
                  <div className="text-[10px] text-on-surface-variant font-mono space-y-0.5 mt-1">
                    {startTime && startTime !== '—' && (
                      <p className="flex items-center gap-1">
                        <Clock className="h-3 w-3 shrink-0" />
                        Start: {formatTime(startTime)}
                      </p>
                    )}
                    {completionTime && completionTime !== '—' && (
                      <p className="flex items-center gap-1">
                        <CheckCircle2 className="h-3 w-3 shrink-0 text-tertiary" />
                        End: {formatTime(completionTime)}
                      </p>
                    )}
                    {durationMs > 0 && (
                      <p className="flex items-center gap-1">
                        <Activity className="h-3 w-3 shrink-0" />
                        Duration: {formatDuration(durationMs)}
                      </p>
                    )}
                    {generated && (
                      <p className="flex items-center gap-1 text-tertiary">
                        <FileText className="h-3 w-3 shrink-0" />
                        Artifact generated
                      </p>
                    )}
                    {execStatus === 'failed' && (
                      <p className="flex items-center gap-1 text-error">
                        <AlertCircle className="h-3 w-3 shrink-0" />
                        {errorCount > 0 ? `${errorCount} error(s)` : 'Failed'}
                      </p>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </section>
      ) : latestProject ? null : null}

      {/* Execution Timeline + Live Logs */}
      <div className="grid grid-cols-12 gap-6">
        {/* Execution Timeline */}
        <div className="col-span-7 glass-panel rounded-xl flex flex-col overflow-hidden min-h-[300px]">
          <div className="p-4 border-b border-outline-variant bg-surface-container-low/50 flex items-center gap-2">
            <ListChecks className="h-5 w-5 text-primary" />
            <h3 className="text-headline-sm text-[16px] text-on-surface">Project Execution Timeline</h3>
          </div>
          <div className="flex-1 p-4 font-mono text-code-label overflow-y-auto">
            {executionsLoading ? (
              <div className="space-y-3">
                {Array.from({ length: 4 }).map((_, i) => (
                  <Skeleton key={i} className="h-8 bg-surface-container-high" />
                ))}
              </div>
            ) : hasExecutions ? (
              <div className="space-y-0">
                <div className="flex border-b border-outline-variant/30 pb-2 text-outline text-[10px]">
                  <div className="w-28 shrink-0">Agent</div>
                  <div className="w-20 shrink-0 text-center">Status</div>
                  <div className="w-24 shrink-0 text-center">Duration</div>
                  <div className="w-24 shrink-0 text-center">Time</div>
                  <div className="flex-1 text-center">Artifact</div>
                </div>
                {executionsData.executions.map((ex) => (
                  <div
                    key={ex.agent_type}
                    className={`flex items-center py-2.5 text-[11px] border-b border-outline-variant/10 ${
                      ex.status === 'running' ? 'bg-primary/5' : ''
                    }`}
                  >
                    <div className="w-28 shrink-0 text-on-surface font-semibold flex items-center gap-1.5">
                      <span className={`w-1.5 h-1.5 rounded-full ${
                        ex.status === 'completed' ? 'bg-tertiary' :
                        ex.status === 'running' ? 'bg-primary animate-pulse' :
                        ex.status === 'failed' ? 'bg-error' :
                        'bg-outline-variant'
                      }`} />
                      {AGENT_WORKFLOW_LABELS[ex.agent_type] || ex.agent_type}
                    </div>
                    <div className="w-20 shrink-0 text-center">
                      <span className={`text-[10px] uppercase font-bold ${
                        ex.status === 'completed' ? 'text-tertiary' :
                        ex.status === 'running' ? 'text-primary' :
                        ex.status === 'failed' ? 'text-error' :
                        'text-outline-variant'
                      }`}>
                        {ex.status}
                      </span>
                    </div>
                    <div className="w-24 shrink-0 text-center text-on-surface-variant">
                      {formatDuration(ex.duration_ms)}
                    </div>
                    <div className="w-24 shrink-0 text-center text-on-surface-variant">
                      {formatTime(ex.completed_at || ex.started_at)}
                    </div>
                    <div className="flex-1 text-center">
                      {ex.artifact_generated ? (
                        <span className="text-tertiary flex items-center justify-center gap-1">
                          <CheckCircle2 className="h-3 w-3" /> Generated
                        </span>
                      ) : ex.status === 'failed' ? (
                        <span className="text-error flex items-center justify-center gap-1">
                          <AlertCircle className="h-3 w-3" /> {ex.error_count > 0 ? `${ex.error_count} error(s)` : 'Failed'}
                        </span>
                      ) : (
                        <span className="text-outline-variant">—</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            ) : detail ? (
              <div className="flex items-center justify-center h-full text-on-surface-variant text-body-sm">
                No execution data available yet. Pipeline may still be starting.
              </div>
            ) : (
              <div className="flex items-center justify-center h-full text-on-surface-variant text-body-sm">
                No data available yet.
              </div>
            )}
          </div>
        </div>

        {/* Live Logs */}
        <div className="col-span-5 glass-panel rounded-xl flex flex-col overflow-hidden min-h-[300px]">
          <div className="p-4 border-b border-outline-variant bg-surface-container-low/50 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Terminal className="h-5 w-5 text-primary" />
              <h3 className="text-headline-sm text-[16px] text-on-surface">Live Logs</h3>
            </div>
            {hasLogs && (
              <span className="text-code-label text-outline-variant font-mono text-[10px]">
                {logsData.entries.length} entries
              </span>
            )}
          </div>
          <div className="flex-1 overflow-y-auto font-mono text-code-label bg-[#0a0a0a]">
            {logsLoading ? (
              <div className="p-4 space-y-2">
                {Array.from({ length: 5 }).map((_, i) => (
                  <Skeleton key={i} className="h-4 bg-surface-container-high w-full" />
                ))}
              </div>
            ) : hasLogs ? (
              <div className="p-3 space-y-1">
                {logsData.entries.map((entry: ExecutionLogEntry, i: number) => (
                  <div
                    key={i}
                    className={`text-[10px] leading-5 ${
                      entry.error_count > 0 ? 'text-error' :
                      entry.status === 'completed' ? 'text-tertiary' :
                      entry.agent === 'persistence' ? 'text-primary' :
                      'text-on-surface-variant'
                    }`}
                  >
                    <span className="text-outline">[{formatTime(entry.timestamp)}]</span>{' '}
                    <span className="text-outline-variant">[{entry.agent.toUpperCase()}]</span>{' '}
                    <span>{entry.status}</span>
                    {entry.completed_steps && entry.completed_steps.length > 0 && (
                      <span className="text-outline-variant">
                        {' '}steps: {entry.completed_steps.join(', ')}
                      </span>
                    )}
                    {entry.error_count > 0 && (
                      <span className="text-error"> [{entry.error_count} error(s)]</span>
                    )}
                  </div>
                ))}
              </div>
            ) : detail ? (
              <div className="flex items-center justify-center h-full text-on-surface-variant text-body-sm p-4 text-center">
                No logs available yet. They will appear once the pipeline starts executing.
              </div>
            ) : (
              <div className="flex items-center justify-center h-full text-on-surface-variant text-body-sm p-4 text-center">
                No data available yet.
              </div>
            )}
            {hasLogs && logsData.entries.length > 0 && (
              <div className="sticky bottom-0 p-2 text-center text-[9px] text-outline-variant bg-[#0a0a0a]/80">
                End of log
              </div>
            )}
          </div>
        </div>
      </div>

      {/* New Project Form */}
      <div id="new-project-section">
        <Card glass className="max-w-3xl mx-auto">
          <CardHeader>
            <CardTitle>Generate a Software Project</CardTitle>
            <CardDescription>
              Describe your software idea and let the AI development team build it for you.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="space-y-2">
                <label className="text-body-sm text-on-surface-variant">Idea</label>
                <Textarea
                  placeholder="A microservice-based task management system with real-time collaboration..."
                  value={idea}
                  onChange={(e) => setIdea(e.target.value)}
                  rows={5}
                  className="resize-y min-h-[120px] bg-[#000] border-outline-variant text-on-surface placeholder:text-outline-variant focus:border-primary focus:ring-1 focus:ring-primary font-mono text-sm"
                />
                {mutation.isError && (
                  <p className="text-body-sm text-error mt-2">
                    {mutation.error?.message || 'Failed to create project'}
                  </p>
                )}
                {mutation.data && (
                  <p className="text-body-sm text-tertiary mt-2">
                    Project created! Redirecting to monitor...
                  </p>
                )}
              </div>

              <div className="space-y-2">
                <label className="text-body-sm text-on-surface-variant">Constraints (optional)</label>
                <Textarea
                  placeholder='{"tech_stack": "Python, FastAPI, PostgreSQL", "ui_framework": "React"}'
                  value={constraintsText}
                  onChange={(e) => setConstraintsText(e.target.value)}
                  rows={3}
                  className="resize-y font-mono text-sm bg-[#000] border-outline-variant text-on-surface placeholder:text-outline-variant focus:border-primary focus:ring-1 focus:ring-primary"
                />
                {constraintsText.trim() && (
                  (() => {
                    try {
                      JSON.parse(constraintsText.trim());
                      return <p className="text-xs text-tertiary mt-1">Valid JSON</p>;
                    } catch {
                      return <p className="text-xs text-error mt-1">Invalid JSON</p>;
                    }
                  })()
                )}
              </div>

              <Button
                type="submit"
                size="lg"
                variant="gradient"
                className="w-full gap-2"
                disabled={mutation.isPending || idea.trim().length < 10}
              >
                {mutation.isPending ? (
                  <Loader2 className="h-5 w-5 animate-spin" />
                ) : (
                  <Sparkles className="h-5 w-5" />
                )}
                {mutation.isPending ? 'Generating...' : 'Generate Project'}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
