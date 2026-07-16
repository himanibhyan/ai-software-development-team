import { CopyButton } from '@/components/ui/copy-button';

interface SourceCodeViewProps {
  data: Record<string, unknown>;
}

export function SourceCodeView({ data }: SourceCodeViewProps) {
  const tree = data as {
    root?: string;
    files?: Array<{
      path: string;
      content: string;
      language?: string;
    }>;
    dependency_files?: string[];
  };

  if (!tree.files || tree.files.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">No source code files generated.</p>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-foreground">Source Code</h2>
        <p className="text-sm text-muted-foreground">
          {tree.files.length} file{tree.files.length !== 1 ? 's' : ''}
          {tree.root ? ` in ${tree.root}` : ''}
        </p>
      </div>

      {tree.dependency_files && tree.dependency_files.length > 0 && (
        <div className="text-xs text-muted-foreground">
          Dependency files: {tree.dependency_files.join(', ')}
        </div>
      )}

      <div className="space-y-4">
        {tree.files.map((file, i) => (
          <div key={i} className="panel rounded-lg overflow-hidden">
            <div className="flex items-center justify-between px-4 py-2.5 border-b border-border">
              <div className="flex items-center gap-2 min-w-0">
                <span className="text-xs text-muted-foreground">·</span>
                <span className="text-sm font-mono text-foreground truncate">{file.path}</span>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                {file.language && (
                  <span className="text-[10px] text-muted-foreground uppercase tracking-wider">{file.language}</span>
                )}
                <CopyButton text={file.content} />
              </div>
            </div>
            <pre className="text-xs p-4 overflow-x-auto bg-[#0a0a0a] leading-relaxed">
              <code className="text-foreground/80">{file.content}</code>
            </pre>
          </div>
        ))}
      </div>
    </div>
  );
}
