interface ArchitectureViewProps {
  data: Record<string, unknown>;
}

export function ArchitectureView({ data }: ArchitectureViewProps) {
  const arch = data as {
    title?: string;
    overview?: string;
    architecture_pattern?: string;
    components?: Array<{
      name: string;
      description: string;
      technology?: string;
      responsibilities?: string[];
      dependencies?: string[];
    }>;
    data_flow?: Array<Record<string, string>>;
    tech_stack?: Record<string, string>;
    deployment_strategy?: string;
    security_considerations?: string[];
    scalability_notes?: string;
    monitoring_strategy?: string;
    folder_structure?: {
      root?: string;
      entries?: Array<{ name: string; type?: string; children?: Array<{ name: string; type?: string }>; description?: string }>;
    };
    database_design?: {
      engine?: string;
      tables?: Array<{ name: string; columns: Array<{ name: string; type?: string; constraints?: string }>; description: string; relationships?: string[] }>;
      orm?: string;
      caching_strategy?: string;
    };
    api_spec?: {
      protocol?: string;
      base_url?: string;
      endpoints?: Array<{ path: string; method: string; description: string }>;
      auth_method?: string;
    };
  };

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-xl font-bold text-foreground">{arch.title ?? 'Architecture'}</h2>
        {arch.architecture_pattern && (
          <p className="text-sm text-muted-foreground mt-1">
            Pattern: {arch.architecture_pattern}
          </p>
        )}
      </div>

      {arch.overview && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-2">Overview</h3>
          <p className="text-sm text-foreground/80 leading-relaxed whitespace-pre-wrap">
            {arch.overview}
          </p>
        </section>
      )}

      {arch.components && arch.components.length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-3">
            Components ({arch.components.length})
          </h3>
          <div className="space-y-3">
            {arch.components.map((c, i) => (
              <div key={i} className="panel rounded-lg p-4">
                <div className="flex items-center justify-between mb-2">
                  <h4 className="text-sm font-medium text-foreground">{c.name}</h4>
                  {c.technology && (
                    <span className="text-xs bg-muted/50 text-muted-foreground px-2 py-0.5 rounded">
                      {c.technology}
                    </span>
                  )}
                </div>
                <p className="text-sm text-foreground/70 leading-relaxed mb-2">
                  {c.description}
                </p>
                {c.responsibilities && c.responsibilities.length > 0 && (
                  <div>
                    <p className="text-xs text-muted-foreground font-medium mb-1">Responsibilities</p>
                    <ul className="space-y-0.5">
                      {c.responsibilities.map((r, j) => (
                        <li key={j} className="text-xs text-foreground/60 flex items-start gap-1.5">
                          <span className="text-primary mt-0.5">—</span>
                          {r}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                {c.dependencies && c.dependencies.length > 0 && (
                  <p className="text-xs text-muted-foreground mt-2">
                    Dependencies: {c.dependencies.join(', ')}
                  </p>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {arch.tech_stack && Object.keys(arch.tech_stack).length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-3">Tech Stack</h3>
          <div className="border border-border rounded-lg overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-muted/50">
                  <th className="text-left p-3 font-medium text-muted-foreground text-xs uppercase tracking-wider">Category</th>
                  <th className="text-left p-3 font-medium text-muted-foreground text-xs uppercase tracking-wider">Choice</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(arch.tech_stack).map(([k, v]) => (
                  <tr key={k} className="border-t border-border">
                    <td className="p-3 capitalize text-foreground/80">{k}</td>
                    <td className="p-3 font-mono text-xs text-muted-foreground">{v}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {arch.deployment_strategy && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-2">Deployment Strategy</h3>
          <p className="text-sm text-foreground/80 leading-relaxed whitespace-pre-wrap">
            {arch.deployment_strategy}
          </p>
        </section>
      )}

      {arch.security_considerations && arch.security_considerations.length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-2">Security Considerations</h3>
          <ul className="space-y-1">
            {arch.security_considerations.map((s, i) => (
              <li key={i} className="text-sm text-foreground/80 flex items-start gap-2">
                <span className="text-primary mt-1.5 shrink-0">—</span>
                {s}
              </li>
            ))}
          </ul>
        </section>
      )}

      {arch.folder_structure?.entries && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-2">Folder Structure</h3>
          <pre className="text-xs bg-[#0a0a0a] p-4 rounded-lg border border-border overflow-x-auto leading-relaxed text-foreground/80">
            {renderFolderTree(arch.folder_structure.root ?? 'root', arch.folder_structure.entries, '')}
          </pre>
        </section>
      )}
    </div>
  );
}

function renderFolderTree(
  _root: string,
  entries: Array<{ name: string; type?: string; children?: Array<{ name: string; type?: string }>; description?: string }>,
  indent: string
): string {
  let result = '';
  for (const e of entries) {
    const icon = e.type === 'directory' ? '▸' : '·';
    result += `${indent}${icon} ${e.name}${e.description ? `  # ${e.description}` : ''}\n`;
    if (e.type === 'directory' && e.children) {
      result += renderFolderTree('', e.children, indent + '  ');
    }
  }
  return result;
}
