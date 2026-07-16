interface RequirementsViewProps {
  data: Record<string, unknown>;
}

export function RequirementsView({ data }: RequirementsViewProps) {
  const reqs = data as {
    title?: string;
    purpose?: string;
    scope?: string;
    functional_requirements?: Array<{
      id: string;
      description: string;
      priority: string;
    }>;
    non_functional_requirements?: Array<{
      id: string;
      description: string;
      category: string;
    }>;
    user_stories?: Array<{
      id: string;
      description: string;
      priority: string;
    }>;
    constraints?: string[];
    assumptions?: string[];
    open_issues?: string[];
  };

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-xl font-bold text-foreground">{reqs.title ?? 'Requirements'}</h2>
      </div>

      {reqs.purpose && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-2">Purpose</h3>
          <p className="text-sm text-foreground/80 leading-relaxed whitespace-pre-wrap">
            {reqs.purpose}
          </p>
        </section>
      )}

      {reqs.scope && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-2">Scope</h3>
          <p className="text-sm text-foreground/80 leading-relaxed whitespace-pre-wrap">
            {reqs.scope}
          </p>
        </section>
      )}

      {reqs.functional_requirements && reqs.functional_requirements.length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-3">
            Functional Requirements ({reqs.functional_requirements.length})
          </h3>
          <div className="border border-border rounded-lg overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-muted/50">
                  <th className="text-left p-3 font-medium text-muted-foreground text-xs uppercase tracking-wider">ID</th>
                  <th className="text-left p-3 font-medium text-muted-foreground text-xs uppercase tracking-wider">Description</th>
                  <th className="text-left p-3 font-medium text-muted-foreground text-xs uppercase tracking-wider">Priority</th>
                </tr>
              </thead>
              <tbody>
                {reqs.functional_requirements.map((fr) => (
                  <tr key={fr.id} className="border-t border-border">
                    <td className="p-3 font-mono text-xs text-muted-foreground">{fr.id}</td>
                    <td className="p-3 text-foreground/80">{fr.description}</td>
                    <td className="p-3 text-foreground/60">{fr.priority}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {reqs.non_functional_requirements && reqs.non_functional_requirements.length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-3">
            Non-Functional Requirements ({reqs.non_functional_requirements.length})
          </h3>
          <div className="border border-border rounded-lg overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-muted/50">
                  <th className="text-left p-3 font-medium text-muted-foreground text-xs uppercase tracking-wider">ID</th>
                  <th className="text-left p-3 font-medium text-muted-foreground text-xs uppercase tracking-wider">Description</th>
                  <th className="text-left p-3 font-medium text-muted-foreground text-xs uppercase tracking-wider">Category</th>
                </tr>
              </thead>
              <tbody>
                {reqs.non_functional_requirements.map((nfr) => (
                  <tr key={nfr.id} className="border-t border-border">
                    <td className="p-3 font-mono text-xs text-muted-foreground">{nfr.id}</td>
                    <td className="p-3 text-foreground/80">{nfr.description}</td>
                    <td className="p-3 text-foreground/60 capitalize">{nfr.category}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {reqs.user_stories && reqs.user_stories.length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-3">
            User Stories ({reqs.user_stories.length})
          </h3>
          <div className="space-y-2">
            {reqs.user_stories.map((us) => (
              <div key={us.id} className="border border-border rounded-lg p-3 text-sm">
                <span className="font-mono text-xs text-muted-foreground">{us.id}</span>{' '}
                <span className="text-foreground/80">{us.description}</span>
                <span className="ml-2 text-xs text-muted-foreground">({us.priority})</span>
              </div>
            ))}
          </div>
        </section>
      )}

      {reqs.constraints && reqs.constraints.length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-2">Constraints</h3>
          <ul className="space-y-1">
            {reqs.constraints.map((c, i) => (
              <li key={i} className="text-sm text-foreground/80 flex items-start gap-2">
                <span className="text-primary mt-1.5 shrink-0">—</span>
                {c}
              </li>
            ))}
          </ul>
        </section>
      )}

      {reqs.assumptions && reqs.assumptions.length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-2">Assumptions</h3>
          <ul className="space-y-1">
            {reqs.assumptions.map((a, i) => (
              <li key={i} className="text-sm text-foreground/80 flex items-start gap-2">
                <span className="text-primary mt-1.5 shrink-0">—</span>
                {a}
              </li>
            ))}
          </ul>
        </section>
      )}

      {reqs.open_issues && reqs.open_issues.length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-2">Open Issues</h3>
          <ul className="space-y-1">
            {reqs.open_issues.map((o, i) => (
              <li key={i} className="text-sm text-foreground/80 flex items-start gap-2">
                <span className="text-primary mt-1.5 shrink-0">—</span>
                {o}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
