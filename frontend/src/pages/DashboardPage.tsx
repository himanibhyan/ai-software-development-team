import { useState, useEffect, useRef } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useCreateProject } from '@/hooks/useCreateProject';
import { useProjects } from '@/hooks/useProjects';
import { useProjectDetail } from '@/hooks/useProjectDetail';
import { useProjectExecutions } from '@/hooks/useProjectExecutions';
import { useExecutionLogs } from '@/hooks/useExecutionLogs';
import { useMetrics } from '@/hooks/useMetrics';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Loader2, CheckCircle2, Clock,
  AlertCircle, X, ChevronDown, Terminal,
} from 'lucide-react';
import { AGENT_TO_FIELD, AGENT_WORKFLOW_LABELS, AGENT_ORDER, AGENT_LABELS } from '@/lib/types';
import type { AgentExecution, ExecutionLogEntry } from '@/lib/types';

const PLACEHOLDER_EXAMPLES = [
  'Build a legal AI assistant',
  'Build a SaaS CRM',
  'Build an Airbnb for pet sitters',
  'Build a healthcare dashboard',
  'Build an AI study planner',
];

const ORCHESTRATION_STEPS = [
  'Idea received',
  'Understanding requirements...',
  'Planning architecture...',
  'Assigning AI engineers...',
  'Preparing workspace...',
];

function formatTime(iso: string | null | undefined): string {
  if (!iso) return '—';
  return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

function formatDuration(ms: number): string {
  if (ms <= 0) return '—';
  if (ms < 1000) return `${ms}ms`;
  if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
  const minutes = Math.floor(ms / 60000);
  const seconds = Math.round((ms % 60000) / 1000);
  return `${minutes}m ${seconds}s`;
}

const ARTIFACT_ITEMS = [
  { key: 'requirements', label: 'Requirements' },
  { key: 'architecture', label: 'Architecture' },
  { key: 'source_code', label: 'Source Code' },
  { key: 'test_suite', label: 'Tests' },
  { key: 'review_report', label: 'Review' },
  { key: 'documentation', label: 'Documentation' },
] as const;

export default function DashboardPage() {
  const [idea, setIdea] = useState('');
  const [constraintsText, setConstraintsText] = useState('');
  const [constraintsExpanded, setConstraintsExpanded] = useState(false);
  const [placeholderIndex, setPlaceholderIndex] = useState(0);
  const [orchestrating, setOrchestrating] = useState(false);
  const [orchestrationStep, setOrchestrationStep] = useState(-1);
  const [orchestrationComplete, setOrchestrationComplete] = useState(false);

  const navigate = useNavigate();
  const mutation = useCreateProject();

  const { data: metrics } = useMetrics();
  const { data: projectsData } = useProjects({ page: 1, pageSize: 5 });

  const latestProject = projectsData?.items?.[0];
  const { data: detail } = useProjectDetail(latestProject?.id);
  const { data: executionsData } = useProjectExecutions(latestProject?.id);
  const { data: logsData, isLoading: logsLoading } = useExecutionLogs(latestProject?.id, 30);

  const orchestrationTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    const interval = setInterval(() => {
      setPlaceholderIndex((i) => (i + 1) % PLACEHOLDER_EXAMPLES.length);
    }, 3000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (!orchestrating) return;
    if (orchestrationStep >= ORCHESTRATION_STEPS.length - 1) {
      orchestrationTimerRef.current = setTimeout(() => {
        setOrchestrationComplete(true);
      }, 1200);
      return () => {
        if (orchestrationTimerRef.current) clearTimeout(orchestrationTimerRef.current);
      };
    }
    orchestrationTimerRef.current = setTimeout(() => {
      setOrchestrationStep((s) => s + 1);
    }, 900);
    return () => {
      if (orchestrationTimerRef.current) clearTimeout(orchestrationTimerRef.current);
    };
  }, [orchestrating, orchestrationStep]);

  useEffect(() => {
    if (mutation.data && orchestrationComplete) {
      navigate(`/projects/${mutation.data.project_id}/monitor`);
    }
  }, [mutation.data, orchestrationComplete, navigate]);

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

    setOrchestrating(true);
    setOrchestrationStep(0);
    setOrchestrationComplete(false);
    mutation.mutate({ idea: idea.trim(), constraints });
  };

  const [dumpDetail, setDumpDetail] = useState<any | null>(null);

  const detailActive = detail?.status === 'running' || detail?.status === 'pending' || detail?.status === 'refining';

  const hasLogs = logsData && logsData.entries.length > 0;
  const hasExecutions = executionsData && executionsData.executions.length > 0;
  const execByAgent: Record<string, AgentExecution> = {};
  if (hasExecutions) {
    for (const ex of executionsData.executions) {
      execByAgent[ex.agent_type] = ex;
    }
  }

  return (
    <div>
      {/* ── Hero Section ──────────────────────────────────── */}
      <section
        id="new-project-section"
        className="relative flex flex-col items-center px-6 pt-40 pb-32"
      >
        <div className="max-w-3xl w-full mx-auto text-center animate-fade-up">
          <h1 className="text-[68px] md:text-[80px] leading-none font-bold tracking-[-0.04em] text-foreground">
            RELAY
          </h1>
          <h1 className="text-[68px] md:text-[80px] leading-none font-bold tracking-[-0.04em] text-primary mt-[-4px]">
            CODE
          </h1>

          <p className="mt-6 text-lg md:text-xl text-foreground font-medium leading-snug max-w-lg mx-auto">
            Build production-ready software from a single idea.
          </p>
          <p className="mt-3 text-sm text-muted-foreground leading-relaxed max-w-md mx-auto">
            Relay Code orchestrates a team of autonomous AI engineers that plan, design, develop, test and prepare your application for deployment.
          </p>
        </div>

        <div className="absolute bottom-8 text-muted-foreground/40 animate-fade-in">
          <ChevronDown className="h-5 w-5" />
        </div>
      </section>

      {/* ── Prompt Composer ───────────────────────────────── */}
      <section className="px-6 pb-16 max-w-4xl mx-auto">
        <form onSubmit={handleSubmit}>
          <div className="bg-[#181818] border border-border rounded-xl p-5 transition-all focus-within:border-primary">
            <textarea
              value={idea}
              onChange={(e) => setIdea(e.target.value)}
              placeholder={PLACEHOLDER_EXAMPLES[placeholderIndex]}
              disabled={orchestrating || mutation.isPending}
              rows={3}
              className="w-full bg-transparent border-none focus:ring-0 text-lg text-foreground placeholder:text-muted-foreground/40 resize-none custom-scrollbar outline-none"
            />
            <div className="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-border mt-4">
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => setConstraintsExpanded(!constraintsExpanded)}
                  className="flex items-center gap-1.5 px-3 py-1.5 bg-[#111111] border border-border rounded-lg text-xs text-muted-foreground hover:border-primary transition-colors duration-200"
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><line x1="12" y1="8" x2="12" y2="16"/><line x1="8" y1="12" x2="16" y2="12"/></svg>
                  Constraints
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setConstraintsExpanded(true);
                    setConstraintsText(prev => prev || '{\n  "tech_stack": {\n    "framework": "React"\n  }\n}');
                  }}
                  className="flex items-center gap-1.5 px-3 py-1.5 bg-[#111111] border border-border rounded-lg text-xs text-muted-foreground hover:border-primary transition-colors duration-200"
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
                  Framework
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setConstraintsExpanded(true);
                    setConstraintsText(prev => prev || '{\n  "tech_stack": {\n    "database": "PostgreSQL"\n  }\n}');
                  }}
                  className="flex items-center gap-1.5 px-3 py-1.5 bg-[#111111] border border-border rounded-lg text-xs text-muted-foreground hover:border-primary transition-colors duration-200"
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>
                  Database
                </button>
              </div>
              <Button
                type="submit"
                className="px-6 bg-primary text-white rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors duration-200 flex items-center gap-2"
                disabled={orchestrating || mutation.isPending || idea.trim().length < 10}
              >
                {orchestrating || mutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                )}
                {orchestrating ? 'Preparing...' : mutation.isPending ? 'Generating...' : 'Build'}
              </Button>
            </div>

            {constraintsExpanded && (
              <div className="mt-4">
                <Textarea
                  placeholder='{"tech_stack": "Python, FastAPI, PostgreSQL", "ui_framework": "React"}'
                  value={constraintsText}
                  onChange={(e) => setConstraintsText(e.target.value)}
                  rows={2}
                  className="font-mono text-sm bg-[#111111] border border-border text-foreground placeholder:text-muted-foreground/40 resize-none rounded-lg focus:border-primary transition-colors duration-200"
                  disabled={orchestrating || mutation.isPending}
                />
              </div>
            )}

            {mutation.isError && (
              <p className="text-sm text-destructive mt-3">{mutation.error?.message || 'Failed to create project'}</p>
            )}
          </div>
        </form>
      </section>

      {/* ── Metrics (compact) ─────────────────────────────── */}
      {metrics && (
        <section className="px-6 pb-16 max-w-6xl mx-auto">
          <div className="flex items-center gap-8 justify-center flex-wrap">
            {[
              { label: 'Total', value: metrics.total_projects },
              { label: 'Completed', value: metrics.completed_projects, color: 'text-primary' },
              { label: 'Failed', value: metrics.failed_projects, color: 'text-destructive' },
              { label: 'Running', value: metrics.running_projects, color: 'text-primary' },
              { label: 'Artifacts', value: metrics.total_artifacts },
              { label: 'Avg Time', value: metrics.average_generation_time_seconds > 0 ? formatDuration(metrics.average_generation_time_seconds * 1000) : '—' },
            ].map((stat) => (
              <div key={stat.label} className="text-center">
                <p className="text-[10px] uppercase tracking-widest text-muted-foreground font-medium">{stat.label}</p>
                <p className={`text-lg font-semibold mt-0.5 ${stat.color || 'text-foreground'}`}>{stat.value}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* ── Grid: Recent Projects + Active Execution ──────── */}
      <section className="px-6 pb-24 max-w-6xl mx-auto">
        <div className="grid grid-cols-12 gap-6">
          {/* Recent Projects */}
          <div className="col-span-12 lg:col-span-8 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold text-foreground">Recent Projects</h3>
              <Button variant="ghost" size="sm" asChild>
                <Link to="/history" className="text-xs text-primary hover:underline">View All</Link>
              </Button>
            </div>

            {projectsData && projectsData.items.length > 0 ? (
              <div className="space-y-2">
                {projectsData.items.map((project) => (
                  <Link
                    key={project.id}
                    to={`/projects/${project.id}`}
                    className="group flex items-center justify-between p-4 bg-[#181818] border border-border rounded-lg hover:border-primary/50 transition-colors duration-200"
                  >
                    <div className="flex items-center gap-4 min-w-0">
                      <div className="w-10 h-10 bg-[#2a2a2a] rounded flex items-center justify-center shrink-0">
                        <svg width="18" height="18" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
                          <rect x="2" y="2" width="28" height="28" rx="6" stroke="#6366f1" strokeWidth="1.5" />
                          <rect x="10" y="10" width="12" height="12" rx="2" stroke="#6366f1" strokeWidth="1" opacity="0.4" />
                        </svg>
                      </div>
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-foreground truncate">{project.idea}</p>
                        <p className="text-xs text-muted-foreground mt-0.5">
                          {new Date(project.created_at).toLocaleDateString()} — {project.artifact_count} artifact{project.artifact_count !== 1 ? 's' : ''}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-4 shrink-0">
                      <span className={`text-[10px] uppercase tracking-wider font-semibold px-2 py-0.5 rounded border ${
                        project.status === 'completed' ? 'border-primary/30 text-primary' :
                        project.status === 'running' || project.status === 'refining' ? 'border-primary/30 text-primary' :
                        project.status === 'failed' ? 'border-destructive/30 text-destructive' :
                        'border-border text-muted-foreground'
                      }`}>
                        {project.status}
                      </span>
                    </div>
                  </Link>
                ))}
              </div>
            ) : (
              <div className="p-8 text-center bg-[#181818] border border-border rounded-lg">
                <p className="text-sm text-foreground font-medium mb-1">No projects yet</p>
                <p className="text-xs text-muted-foreground">Your builds will appear here.</p>
              </div>
            )}
          </div>

          {/* Active Execution */}
          <div className="col-span-12 lg:col-span-4">
            <div className="bg-[#181818] border border-border rounded-xl p-5 h-full">
              <div className="flex items-center gap-2 mb-5">
                <h3 className="text-sm font-medium text-foreground">Pipeline</h3>
              </div>
              {detail ? (
                <div className="relative">
                  <div className="absolute left-[11px] top-0 bottom-0 w-px bg-border" />
                  <div className="space-y-5 relative">
                    {AGENT_ORDER.map((agent) => {
                      const label = AGENT_LABELS[agent];
                      const field = AGENT_TO_FIELD[agent];
                      const generated = detail[field] != null;
                      const exec = execByAgent[agent];
                      const execStatus = exec?.status ?? (generated ? 'completed' : detailActive ? 'running' : 'pending');

                      const isCompleted = execStatus === 'completed' || generated;
                      const isActiveStage = execStatus === 'running' || (!isCompleted && detailActive && !generated && AGENT_ORDER.indexOf(agent) === AGENT_ORDER.findIndex((a) => {
                        const f = AGENT_TO_FIELD[a];
                        return detail[f] == null;
                      }));
                      const isPending = !isCompleted && !isActiveStage;

                      return (
                        <div key={agent} className="flex items-start gap-3">
                          <div className={`z-10 w-6 h-6 rounded-full flex items-center justify-center shrink-0 ${
                            isCompleted ? 'bg-primary' :
                            isActiveStage ? 'border-2 border-primary bg-background' :
                            'bg-border'
                          }`}>
                            {isCompleted ? (
                              <CheckCircle2 className="h-3 w-3 text-white" />
                            ) : isActiveStage ? (
                              <div className="w-2 h-2 rounded-full bg-primary" />
                            ) : null}
                          </div>
                          <div className={`pt-0.5 ${isPending ? 'opacity-40' : ''}`}>
                            <span className={`text-xs font-medium ${
                              isCompleted ? 'text-foreground' :
                              isActiveStage ? 'text-primary font-semibold' :
                              'text-muted-foreground'
                            }`}>
                              {label}
                            </span>
                            {isActiveStage && exec?.status === 'running' && (
                              <p className="text-[10px] text-muted-foreground mt-0.5 font-mono">
                                Running...
                              </p>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : (
                <div className="text-center py-8">
                  <p className="text-xs text-muted-foreground">Start a build to see pipeline progress.</p>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* ── Live Execution Logs ──────────────────────────── */}
      <section className="px-6 pb-12 max-w-6xl mx-auto">
        <div className="bg-[#181818] border border-border rounded-xl flex flex-col overflow-hidden">
          <div className="flex items-center justify-between p-4 border-b border-border">
            <div className="flex items-center gap-2">
              <Terminal className="h-4 w-4 text-primary" />
              <h3 className="text-sm font-medium text-foreground">Live Logs</h3>
            </div>
            {hasLogs && (
              <span className="text-[11px] text-muted-foreground font-mono">
                {logsData.entries.length} entr{logsData.entries.length === 1 ? 'y' : 'ies'}
              </span>
            )}
          </div>
          <div className="font-mono bg-background max-h-80 overflow-y-auto custom-scrollbar">
            {logsLoading ? (
              <div className="p-4 space-y-2">
                {Array.from({ length: 5 }).map((_, i) => (
                  <Skeleton key={i} className="h-4 w-full bg-surface-container-high" />
                ))}
              </div>
            ) : hasLogs ? (
              <div className="p-3 space-y-0.5">
                {logsData.entries.map((entry: ExecutionLogEntry, i: number) => (
                  <div
                    key={i}
                    className={`text-[11px] leading-5 ${
                      entry.error_count > 0 ? 'text-destructive' :
                      entry.status === 'completed' ? 'text-primary' :
                      'text-muted-foreground'
                    }`}
                  >
                    <span className="text-muted-foreground/50">[{formatTime(entry.timestamp)}]</span>{' '}
                    <span className="text-muted-foreground">[{entry.agent.toUpperCase()}]</span>{' '}
                    <span>{entry.status}</span>
                    {entry.completed_steps && entry.completed_steps.length > 0 && (
                      <span className="text-muted-foreground/70">
                        {' '}steps: {entry.completed_steps.join(', ')}
                      </span>
                    )}
                    {entry.error_count > 0 && (
                      <span className="text-destructive">
                        {' '}[{entry.error_count} error{entry.error_count > 1 ? 's' : ''}]
                        {entry.error && (
                          <span className="block mt-0.5 text-[10px] leading-tight">
                            {entry.error}
                          </span>
                        )}
                      </span>
                    )}
                  </div>
                ))}
              </div>
            ) : detail ? (
              <div className="flex items-center justify-center h-32 text-xs text-muted-foreground p-4 text-center">
                No logs available yet. They will appear once the pipeline starts executing.
              </div>
            ) : (
              <div className="flex items-center justify-center h-32 text-xs text-muted-foreground p-4 text-center">
                No data available yet.
              </div>
            )}
            {hasLogs && logsData.entries.length > 0 && (
              <div className="sticky bottom-0 p-2 text-center text-[10px] text-muted-foreground/50 bg-background/90">
                End of log
              </div>
            )}
          </div>
        </div>
      </section>

      {/* ── Build Artifacts ──────────────────────────────── */}
      {detail && detail.status === 'completed' && (
        <section className="px-6 pb-24 max-w-6xl mx-auto space-y-4">
          <h3 className="text-lg font-semibold text-foreground">Build Artifacts</h3>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
            {ARTIFACT_ITEMS.map(({ key, label }) => {
              const hasData = detail[key as keyof typeof detail] != null;
              return (
                <Link
                  key={key}
                  to={`/projects/${detail.id}`}
                  className="bg-[#181818] border border-border p-4 rounded-lg group hover:border-primary/50 transition-colors duration-200"
                >
                  {hasData ? (
                    <CheckCircle2 className="h-5 w-5 text-primary mb-2" />
                  ) : (
                    <Clock className="h-5 w-5 text-muted-foreground/50 mb-2" />
                  )}
                  <p className={`text-xs font-medium ${hasData ? 'text-foreground' : 'text-muted-foreground'}`}>{label}</p>
                  <p className={`text-[9px] uppercase tracking-wider mt-1 ${hasData ? 'text-primary' : 'text-muted-foreground/50'}`}>
                    {hasData ? 'Generated' : 'Pending'}
                  </p>
                </Link>
              );
            })}
          </div>
        </section>
      )}

      {/* ── Orchestration Overlay ──────────────────────────── */}
      {orchestrating && (
        <div className="fixed inset-0 z-50 bg-background flex items-center justify-center">
          <div className="max-w-xs w-full mx-auto px-6 text-center">
            <div className="flex items-center justify-center gap-3 mb-10">
              <svg width="22" height="22" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
                <rect x="2" y="2" width="28" height="28" rx="6" stroke="#6366f1" strokeWidth="2" />
                <rect x="10" y="10" width="12" height="12" rx="2" stroke="#6366f1" strokeWidth="1.5" opacity="0.6" />
              </svg>
              <span className="text-sm font-semibold text-foreground tracking-tight">RELAY CODE</span>
            </div>

            <p className="text-sm text-muted-foreground mb-8">
              Preparing your build...
            </p>

            <div className="space-y-4 text-left">
              {ORCHESTRATION_STEPS.map((step, i) => {
                const isActive = i === orchestrationStep;
                const isDone = i < orchestrationStep;
                const isPending = i > orchestrationStep;

                return (
                  <div
                    key={i}
                    className={`flex items-center gap-3 transition-all duration-300 ${
                      isPending ? 'opacity-20' : isActive ? 'opacity-100' : 'opacity-60'
                    }`}
                  >
                    {isDone ? (
                      <CheckCircle2 className="h-4 w-4 text-primary shrink-0" />
                    ) : isActive ? (
                      <Loader2 className="h-4 w-4 text-primary animate-spin shrink-0" />
                    ) : (
                      <div className="h-4 w-4 rounded-full border border-muted-foreground shrink-0" />
                    )}
                    <span
                      className={`text-sm ${
                        isDone ? 'text-foreground' : isActive ? 'text-foreground font-medium' : 'text-muted-foreground'
                      }`}
                    >
                      {step}
                    </span>
                  </div>
                );
              })}
            </div>

            {mutation.isError && (
              <div className="mt-8 p-3 border border-destructive/30 rounded-lg">
                <p className="text-sm text-destructive">{mutation.error?.message || 'Build failed.'}</p>
                <button
                  onClick={() => setOrchestrating(false)}
                  className="mt-2 text-xs text-muted-foreground hover:text-foreground underline"
                >
                  Dismiss
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ── Failed Agent Dump Detail Overlay ───────────────── */}
      {dumpDetail && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
          onClick={() => setDumpDetail(null)}
        >
          <div
            className="bg-[#181818] max-w-3xl w-full max-h-[85vh] rounded-xl overflow-hidden border border-border"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between p-4 border-b border-border">
              <div className="flex items-center gap-2">
                <AlertCircle className="h-5 w-5 text-destructive" />
                <h3 className="text-sm font-semibold text-foreground">
                  {AGENT_WORKFLOW_LABELS[dumpDetail.agent] || dumpDetail.agent} — Failed
                </h3>
                <span className="text-[11px] text-muted-foreground font-mono">
                  attempt {dumpDetail.attempt}
                </span>
              </div>
              <button
                onClick={() => setDumpDetail(null)}
                className="text-muted-foreground hover:text-foreground p-1 rounded-lg hover:bg-[#2a2a2a] transition-colors duration-200"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="p-4 overflow-y-auto max-h-[calc(85vh-64px)] space-y-4 font-mono text-[11px]">
              <section>
                <h4 className="text-[10px] uppercase tracking-wider text-destructive font-semibold mb-2">Error</h4>
                <pre className="bg-background p-3 rounded-lg leading-relaxed text-destructive whitespace-pre-wrap break-words max-h-[120px] overflow-y-auto">
                  {dumpDetail.error}
                </pre>
              </section>
              {dumpDetail.stack_trace && (
                <section>
                  <h4 className="text-[10px] uppercase tracking-wider text-muted-foreground font-semibold mb-2">Stack Trace</h4>
                  <pre className="bg-background p-3 rounded-lg leading-relaxed text-muted-foreground whitespace-pre-wrap break-words max-h-[200px] overflow-y-auto">
                    {dumpDetail.stack_trace}
                  </pre>
                </section>
              )}
              {dumpDetail.raw_response && (
                <section>
                  <h4 className="text-[10px] uppercase tracking-wider text-primary font-semibold mb-2">Raw LLM Response</h4>
                  <pre className="bg-background p-3 rounded-lg leading-relaxed text-foreground whitespace-pre-wrap break-words max-h-[250px] overflow-y-auto">
                    {dumpDetail.raw_response}
                  </pre>
                </section>
              )}
              {dumpDetail.system_prompt && (
                <section>
                  <h4 className="text-[10px] uppercase tracking-wider text-primary font-semibold mb-2">System Prompt</h4>
                  <pre className="bg-background p-3 rounded-lg leading-relaxed text-foreground whitespace-pre-wrap break-words max-h-[250px] overflow-y-auto">
                    {dumpDetail.system_prompt}
                  </pre>
                </section>
              )}
              {dumpDetail.user_prompt && (
                <section>
                  <h4 className="text-[10px] uppercase tracking-wider text-primary font-semibold mb-2">User Prompt</h4>
                  <pre className="bg-background p-3 rounded-lg leading-relaxed text-foreground whitespace-pre-wrap break-words max-h-[250px] overflow-y-auto">
                    {dumpDetail.user_prompt}
                  </pre>
                </section>
              )}
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
