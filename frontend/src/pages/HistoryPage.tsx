import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useProjects } from '@/hooks/useProjects';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Eye,
  CheckCircle2,
  Loader2,
  XCircle,
  Clock,
  FileText,
  Plus,
} from 'lucide-react';

const statusConfig: Record<
  string,
  { variant: 'success' | 'destructive' | 'warning' | 'info' | 'secondary'; icon: React.ReactNode; label: string }
> = {
  completed: {
    variant: 'success',
    icon: <CheckCircle2 className="h-3 w-3" />,
    label: 'Completed',
  },
  running: {
    variant: 'info',
    icon: <Loader2 className="h-3 w-3 animate-spin" />,
    label: 'Running',
  },
  refining: {
    variant: 'info',
    icon: <Loader2 className="h-3 w-3 animate-spin" />,
    label: 'Refining',
  },
  pending: {
    variant: 'warning',
    icon: <Clock className="h-3 w-3" />,
    label: 'Pending',
  },
  failed: {
    variant: 'destructive',
    icon: <XCircle className="h-3 w-3" />,
    label: 'Failed',
  },
};

export default function HistoryPage() {
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState('');

  const { data, isLoading, error } = useProjects({
    page,
    pageSize: 20,
    status: statusFilter || undefined,
  });

  return (
    <div className="space-y-8 p-6 max-w-5xl mx-auto">
      <div className="flex items-end justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-headline-md text-foreground">
            Project History
          </h1>
          <p className="text-body-md text-muted-foreground mt-1">
            Browse all previously generated projects.
          </p>
        </div>
        <Button asChild>
          <Link to="/">
            <Plus className="h-4 w-4 mr-1" /> New Project
          </Link>
        </Button>
      </div>

      <div className="flex items-center gap-3">
        <Select
          value={statusFilter || 'all'}
          onValueChange={(v) => {
            setStatusFilter(v === 'all' ? '' : v);
            setPage(1);
          }}
        >
          <SelectTrigger className="w-40 bg-transparent border-border text-foreground">
            <SelectValue placeholder="All Statuses" />
          </SelectTrigger>
          <SelectContent className="bg-[#181818] border-border text-foreground">
            <SelectItem value="all">All Statuses</SelectItem>
            <SelectItem value="completed">Completed</SelectItem>
            <SelectItem value="running">Running</SelectItem>
            <SelectItem value="pending">Pending</SelectItem>
            <SelectItem value="failed">Failed</SelectItem>
            <SelectItem value="refining">Refining</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {isLoading && (
        <div className="space-y-2">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-16 rounded-lg" />
          ))}
        </div>
      )}

      {error && (
        <div className="text-center py-12">
          <p className="text-destructive">Failed to load projects.</p>
        </div>
      )}

      {data && data.items.length === 0 && (
        <div className="text-center py-20">
          <FileText className="h-10 w-10 mx-auto text-muted-foreground mb-4" />
          <p className="text-muted-foreground">No projects found.</p>
          <Button asChild variant="link" className="mt-2">
            <Link to="/">Create your first project</Link>
          </Button>
        </div>
      )}

      {data && data.items.length > 0 && (
        <div className="space-y-1">
          {data.items.map((project) => {
            const cfg =
              statusConfig[project.status] ?? statusConfig.pending;
            return (
              <Link
                key={project.id}
                to={`/projects/${project.id}`}
                className="flex items-center gap-4 px-4 py-3.5 rounded border border-border hover:border-primary/30 transition-colors duration-200 group"
              >
                <div className={`w-1.5 h-1.5 rounded-full shrink-0 ${
                  project.status === 'completed' ? 'bg-primary' :
                  project.status === 'running' || project.status === 'refining' ? 'bg-primary animate-pulse' :
                  project.status === 'failed' ? 'bg-destructive' :
                  'bg-muted-foreground/30'
                }`} />
                <div className="flex-1 min-w-0">
                  <p className="text-body-md font-medium text-foreground truncate">
                    {project.idea}
                  </p>
                  <p className="text-xs text-muted-foreground font-mono mt-0.5">
                    {project.id.slice(0, 8)} — Created {new Date(project.created_at).toLocaleDateString()}
                    {project.artifact_count > 0 && ` — ${project.artifact_count} artifact${project.artifact_count !== 1 ? 's' : ''}`}
                  </p>
                </div>
                <div className="flex items-center gap-3 shrink-0">
                  <span className={`text-xs px-2 py-0.5 rounded-full border ${
                    project.status === 'completed' ? 'border-primary/30 text-primary' :
                    project.status === 'running' || project.status === 'refining' ? 'border-primary/30 text-primary' :
                    project.status === 'failed' ? 'border-destructive/30 text-destructive' :
                    'border-border text-muted-foreground'
                  }`}>
                    {cfg.icon}
                    <span className="ml-1">{cfg.label}</span>
                  </span>
                  <Eye className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity duration-200" />
                </div>
              </Link>
            );
          })}
        </div>
      )}

      {data && data.total_pages > 1 && (
        <div className="flex items-center justify-center gap-3 pt-4">
          <Button
            variant="outline"
            size="sm"
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
          >
            Previous
          </Button>
          <span className="text-sm text-muted-foreground">
            Page {data.page} of {data.total_pages}
          </span>
          <Button
            variant="outline"
            size="sm"
            disabled={page >= data.total_pages}
            onClick={() => setPage((p) => p + 1)}
          >
            Next
          </Button>
        </div>
      )}
    </div>
  );
}
