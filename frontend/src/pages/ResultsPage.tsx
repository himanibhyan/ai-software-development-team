import { useParams, Link } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { useProjectDetail } from '@/hooks/useProjectDetail';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { ScrollArea } from '@/components/ui/scroll-area';
import { RequirementsView } from '@/components/results/RequirementsView';
import { ArchitectureView } from '@/components/results/ArchitectureView';
import { SourceCodeView } from '@/components/results/SourceCodeView';
import { TestsView } from '@/components/results/TestsView';
import { ReviewView } from '@/components/results/ReviewView';
import { DocumentationView } from '@/components/results/DocumentationView';
import { CheckCircle2, Clock, ArrowLeft, Loader2, FileText, Download, Package, ShieldAlert, AlertTriangle, Info } from 'lucide-react';
import api from '@/lib/api';

function downloadJson(data: Record<string, unknown>, filename: string) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

async function downloadProjectZip(projectId: string, filename: string) {
  const response = await api.get(`/projects/${projectId}/download`, {
    responseType: 'blob',
  });
  const blob = response.data;
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

const TABS = [
  { id: 'requirements', label: 'Requirements' },
  { id: 'architecture', label: 'Architecture' },
  { id: 'source_code', label: 'Source Code' },
  { id: 'test_suite', label: 'Tests' },
  { id: 'review_report', label: 'Review' },
  { id: 'documentation', label: 'Documentation' },
  { id: 'validation', label: 'Validation' },
] as const;

interface ValidationFinding {
  severity: 'error' | 'warning' | 'info';
  message: string;
  category: string;
}

interface ValidationData {
  passed: boolean;
  score: number;
  max_score: number;
  findings: ValidationFinding[];
}

export default function ResultsPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { data: project, isLoading, error } = useProjectDetail(projectId);
  const [validation, setValidation] = useState<ValidationData | null>(null);
  const [validationLoading, setValidationLoading] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);

  useEffect(() => {
    if (project?.status === 'completed' && project.source_code) {
      setValidationLoading(true);
      setValidationError(null);
      api.get(`/projects/${project.id}/validate`)
        .then((res) => setValidation(res.data.validation))
        .catch((err) => setValidationError(err.message || 'Failed to load validation'))
        .finally(() => setValidationLoading(false));
    }
  }, [project?.id, project?.status, project?.source_code]);

  if (isLoading) {
    return (
      <div className="space-y-6 p-6 max-w-4xl mx-auto">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-10 w-full max-w-xl" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  if (error || !project) {
    return (
      <div className="text-center py-20 px-6">
        <FileText className="h-10 w-10 mx-auto text-muted-foreground mb-4" />
        <p className="text-muted-foreground">
          {error ? 'Failed to load project.' : 'Project not found.'}
        </p>
        <Button asChild variant="link" className="mt-2">
          <Link to="/">Back to Dashboard</Link>
        </Button>
      </div>
    );
  }

  const isActive =
    project.status === 'running' ||
    project.status === 'pending' ||
    project.status === 'refining';

  return (
    <div className="space-y-8 p-6 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex items-start justify-between flex-wrap gap-4">
        <div className="flex items-start gap-4">
          <Button variant="ghost" size="icon" asChild>
            <Link to="/history">
              <ArrowLeft className="h-5 w-5" />
            </Link>
          </Button>
          <div>
            <h1 className="text-headline-md text-foreground leading-tight">
              {project.idea.length > 80
                ? project.idea.slice(0, 80) + '...'
                : project.idea}
            </h1>
            <p className="text-body-md text-muted-foreground font-mono mt-1">
              {project.id}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3 shrink-0">
          <Badge
            variant={
              project.status === 'completed'
                ? 'success'
                : project.status === 'failed'
                  ? 'destructive'
                  : 'info'
            }
            className="shrink-0"
          >
            {project.status === 'completed' && (
              <CheckCircle2 className="h-3 w-3 mr-1" />
            )}
            {isActive && <Loader2 className="h-3 w-3 mr-1 animate-spin" />}
            {!isActive && project.status !== 'completed' && (
              <Clock className="h-3 w-3 mr-1" />
            )}
            {project.status}
          </Badge>
          {project.source_code && project.status === 'completed' && (
            <Button
              variant="outline"
              size="sm"
              onClick={async () => {
                try {
                  await downloadProjectZip(
                    project.id,
                    `${project.idea.slice(0, 40).toLowerCase().replace(/[^a-z0-9]+/g, '_')}.zip`
                  );
                } catch (e) {
                  console.error('Export failed:', e);
                }
              }}
            >
              <Package className="h-4 w-4 mr-1.5" />
              Export Project (.zip)
            </Button>
          )}
        </div>
      </div>

      {isActive && (
        <div className="panel rounded px-4 py-3 flex items-center gap-3">
          <Loader2 className="h-4 w-4 animate-spin text-primary shrink-0" />
          <span className="text-body-md text-muted-foreground">
            Generation is still in progress. Not all artifacts are available yet.
          </span>
          <Button variant="outline" size="sm" asChild className="ml-auto">
            <Link to={`/projects/${project.id}/monitor`}>
              View Monitor
            </Link>
          </Button>
        </div>
      )}

      {project.status === 'completed' && (
        <Tabs defaultValue="requirements" className="w-full">
          <ScrollArea className="pb-2">
            <TabsList className="inline-flex h-auto p-1 w-max bg-muted/30 rounded gap-1">
              {TABS.map(({ id, label }) => {
                const isValidationTab = id === 'validation';
                const hasData = isValidationTab
                  ? project.source_code != null
                  : project[id as keyof typeof project] != null;
                return (
                  <TabsTrigger
                    key={id}
                    value={id}
                    disabled={!hasData}
                    className="relative text-sm data-[state=active]:bg-[#2a2a2a] data-[state=active]:text-foreground text-muted-foreground px-3 py-1.5 rounded transition-colors duration-200"
                  >
                    {label}
                    {hasData ? (
                      <CheckCircle2 className="h-3 w-3 ml-1.5 text-primary" />
                    ) : (
                      <Clock className="h-3 w-3 ml-1.5 text-muted-foreground" />
                    )}
                  </TabsTrigger>
                );
              })}
            </TabsList>
          </ScrollArea>

          <div className="border-t border-border my-6" />

          {TABS.map(({ id }) => {
            const isValidationTab = id === 'validation';
            const artifactData = isValidationTab
              ? null
              : (project[id as keyof typeof project] as
                  | Record<string, unknown>
                  | undefined);

            if (!isValidationTab && !artifactData) {
              return (
                <TabsContent key={id} value={id}>
                  <div className="text-center py-12 text-muted-foreground">
                    <Clock className="h-8 w-8 mx-auto mb-2" />
                    <p>This artifact has not been generated yet.</p>
                  </div>
                </TabsContent>
              );
            }

            return (
              <TabsContent key={id} value={id} className="mt-0">
                {isValidationTab ? (
                  <div className="space-y-6">
                    {validationLoading ? (
                      <div className="space-y-2">
                        <Skeleton className="h-6 w-48" />
                        <Skeleton className="h-4 w-96" />
                        <Skeleton className="h-4 w-80" />
                        <Skeleton className="h-4 w-64" />
                      </div>
                    ) : validationError ? (
                      <div className="text-center py-12 text-muted-foreground">
                        <AlertTriangle className="h-8 w-8 mx-auto mb-2" />
                        <p>Failed to load validation: {validationError}</p>
                      </div>
                    ) : validation ? (
                      <>
                        <div className="flex items-center gap-4">
                          <div className={`text-4xl font-bold ${validation.passed ? 'text-green-500' : 'text-destructive'}`}>
                            {validation.passed ? '🟢' : '🔴'}
                          </div>
                          <div>
                            <h3 className="text-headline-md font-medium">
                              {validation.passed ? 'Project Health' : 'Validation Failed'}
                            </h3>
                            <p className="text-body-md text-muted-foreground">
                              Validation Score: {validation.score}/{validation.max_score}
                            </p>
                          </div>
                        </div>

                        <div className="grid gap-3">
                          {validation.findings.map((finding, i) => (
                            <div
                              key={i}
                              className={`flex items-start gap-3 px-4 py-3 rounded border ${
                                finding.severity === 'error'
                                  ? 'bg-red-500/5 border-red-500/20'
                                  : finding.severity === 'warning'
                                    ? 'bg-yellow-500/5 border-yellow-500/20'
                                    : 'bg-blue-500/5 border-blue-500/20'
                              }`}
                            >
                              {finding.severity === 'error' ? (
                                <ShieldAlert className="h-4 w-4 mt-0.5 text-destructive shrink-0" />
                              ) : finding.severity === 'warning' ? (
                                <AlertTriangle className="h-4 w-4 mt-0.5 text-yellow-500 shrink-0" />
                              ) : (
                                <Info className="h-4 w-4 mt-0.5 text-blue-500 shrink-0" />
                              )}
                              <div className="flex-1 min-w-0">
                                <p className={`text-sm font-medium ${
                                  finding.severity === 'error'
                                    ? 'text-destructive'
                                    : finding.severity === 'warning'
                                      ? 'text-yellow-600 dark:text-yellow-400'
                                      : 'text-blue-600 dark:text-blue-400'
                                }`}>
                                  {finding.severity.toUpperCase()}
                                </p>
                                <p className="text-sm text-foreground mt-0.5">{finding.message}</p>
                              </div>
                            </div>
                          ))}
                        </div>

                        {validation.findings.length === 0 && (
                          <div className="text-center py-8 text-muted-foreground">
                            <CheckCircle2 className="h-8 w-8 mx-auto mb-2 text-green-500" />
                            <p>All validation checks passed.</p>
                          </div>
                        )}
                      </>
                    ) : (
                      <div className="text-center py-12 text-muted-foreground">
                        <Clock className="h-8 w-8 mx-auto mb-2" />
                        <p>Validation not yet available.</p>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="flex items-start justify-between gap-4 mb-6">
                    <div className="flex-1">
                      {id === 'requirements' && (
                        <RequirementsView data={artifactData!} />
                      )}
                      {id === 'architecture' && (
                        <ArchitectureView data={artifactData!} />
                      )}
                      {id === 'source_code' && (
                        <SourceCodeView data={artifactData!} />
                      )}
                      {id === 'test_suite' && <TestsView data={artifactData!} />}
                      {id === 'review_report' && (
                        <ReviewView data={artifactData!} />
                      )}
                      {id === 'documentation' && (
                        <DocumentationView data={artifactData!} />
                      )}
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      className="shrink-0 mt-1"
                      onClick={() => downloadJson(artifactData!, `${project.id}-${id}.json`)}
                    >
                      <Download className="h-4 w-4 mr-1.5" />
                      Download
                    </Button>
                  </div>
                )}
              </TabsContent>
            );
          })}
        </Tabs>
      )}

      {project.status === 'failed' && (
        <div className="text-center py-12 panel rounded-lg">
          <p className="text-destructive font-medium">
            Project generation failed.
          </p>
          <p className="text-sm text-muted-foreground mt-1">
            Check the backend logs for details.
          </p>
        </div>
      )}

      <div className="text-xs text-muted-foreground font-mono space-y-0.5 border-t border-border pt-4">
        <p>Created: {new Date(project.created_at).toLocaleString()}</p>
        <p>Updated: {new Date(project.updated_at).toLocaleString()}</p>
        {project.completed_at && (
          <p>Completed: {new Date(project.completed_at).toLocaleString()}</p>
        )}
      </div>
    </div>
  );
}
