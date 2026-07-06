import { useParams, Link } from 'react-router-dom';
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
import { CheckCircle2, Clock, ArrowLeft, Loader2, FileText, Download } from 'lucide-react';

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

const TABS = [
  { id: 'requirements', label: 'Requirements' },
  { id: 'architecture', label: 'Architecture' },
  { id: 'source_code', label: 'Source Code' },
  { id: 'test_suite', label: 'Tests' },
  { id: 'review_report', label: 'Review' },
  { id: 'documentation', label: 'Documentation' },
] as const;

export default function ResultsPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { data: project, isLoading, error } = useProjectDetail(projectId);

  if (isLoading) {
    return (
      <div className="space-y-6 p-6">
        <Skeleton className="h-8 w-64 bg-surface-container-high" />
        <Skeleton className="h-10 w-full max-w-xl bg-surface-container-high" />
        <Skeleton className="h-96 w-full bg-surface-container-high" />
      </div>
    );
  }

  if (error || !project) {
    return (
      <div className="text-center py-20">
        <FileText className="h-12 w-12 mx-auto text-on-surface-variant mb-4" />
        <p className="text-on-surface-variant">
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
    <div className="space-y-6 p-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" asChild>
            <Link to="/history">
              <ArrowLeft className="h-5 w-5" />
            </Link>
          </Button>
          <div>
            <h1 className="text-headline-md font-bold text-on-surface">
              {project.idea.length > 80
                ? project.idea.slice(0, 80) + '...'
                : project.idea}
            </h1>
            <p className="text-code-label text-on-surface-variant font-mono mt-0.5">
              {project.id}
            </p>
          </div>
        </div>
        <Badge
          variant={
            project.status === 'completed'
              ? 'success'
              : project.status === 'failed'
                ? 'destructive'
                : 'info'
          }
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
      </div>

      {isActive && (
        <div className="glass-panel rounded-lg px-4 py-3 flex items-center gap-3">
          <Loader2 className="h-4 w-4 animate-spin text-primary" />
          <span className="text-body-sm text-on-surface-variant">
            Generation is still in progress. Not all artifacts are available yet.
          </span>
          <Button variant="outline" size="sm" asChild>
            <Link to={`/projects/${project.id}/monitor`}>
              View Monitor
            </Link>
          </Button>
        </div>
      )}

      {project.status === 'completed' && (
        <Tabs defaultValue="requirements" className="w-full">
          <ScrollArea className="pb-2">
            <TabsList className="inline-flex h-auto p-1 w-max bg-surface-container">
              {TABS.map(({ id, label }) => {
                const hasData = project[id as keyof typeof project] != null;
                return (
                  <TabsTrigger
                    key={id}
                    value={id}
                    disabled={!hasData}
                    className="relative text-body-sm data-[state=active]:bg-surface-container-high data-[state=active]:text-on-surface text-on-surface-variant"
                  >
                    {label}
                    {hasData ? (
                      <CheckCircle2 className="h-3 w-3 ml-1.5 text-tertiary" />
                    ) : (
                      <Clock className="h-3 w-3 ml-1.5 text-on-surface-variant" />
                    )}
                  </TabsTrigger>
                );
              })}
            </TabsList>
          </ScrollArea>

          <div className="border-t border-outline-variant my-2" />

          {TABS.map(({ id }) => {
            const artifactData = project[id as keyof typeof project] as
              | Record<string, unknown>
              | undefined;

            if (!artifactData) {
              return (
                <TabsContent key={id} value={id}>
                  <div className="text-center py-12 text-on-surface-variant">
                    <Clock className="h-8 w-8 mx-auto mb-2" />
                    <p>This artifact has not been generated yet.</p>
                  </div>
                </TabsContent>
              );
            }

            return (
              <TabsContent key={id} value={id} className="mt-4">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1">
                    {id === 'requirements' && (
                      <RequirementsView data={artifactData} />
                    )}
                    {id === 'architecture' && (
                      <ArchitectureView data={artifactData} />
                    )}
                    {id === 'source_code' && (
                      <SourceCodeView data={artifactData} />
                    )}
                    {id === 'test_suite' && <TestsView data={artifactData} />}
                    {id === 'review_report' && (
                      <ReviewView data={artifactData} />
                    )}
                    {id === 'documentation' && (
                      <DocumentationView data={artifactData} />
                    )}
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    className="shrink-0 mt-1"
                    onClick={() => downloadJson(artifactData, `${project.id}-${id}.json`)}
                  >
                    <Download className="h-4 w-4 mr-1.5" />
                    Download
                  </Button>
                </div>
              </TabsContent>
            );
          })}
        </Tabs>
      )}

      {project.status === 'failed' && (
        <div className="text-center py-12 glass-panel rounded-lg">
          <p className="text-error font-medium">
            Project generation failed.
          </p>
          <p className="text-body-sm text-on-surface-variant mt-1">
            Check the backend logs for details.
          </p>
        </div>
      )}

      <div className="text-code-label text-on-surface-variant font-mono space-y-0.5 border-t border-outline-variant pt-4">
        <p>Created: {new Date(project.created_at).toLocaleString()}</p>
        <p>Updated: {new Date(project.updated_at).toLocaleString()}</p>
        {project.completed_at && (
          <p>Completed: {new Date(project.completed_at).toLocaleString()}</p>
        )}
      </div>
    </div>
  );
}
