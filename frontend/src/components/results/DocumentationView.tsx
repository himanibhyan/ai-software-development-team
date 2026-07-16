interface DocumentationViewProps {
  data: Record<string, unknown>;
}

export function DocumentationView({ data }: DocumentationViewProps) {
  const docs = data as {
    readme?: string;
    api_docs?: string;
    setup_guide?: string;
    architecture_overview?: string;
    contributing_guide?: string;
  };

  if (!docs.readme) {
    return (
      <p className="text-sm text-muted-foreground">No documentation generated.</p>
    );
  }

  const sections: Array<{ key: string; label: string }> = [
    { key: 'readme', label: 'README' },
    { key: 'setup_guide', label: 'Setup Guide' },
    { key: 'api_docs', label: 'API Documentation' },
    { key: 'architecture_overview', label: 'Architecture Overview' },
    { key: 'contributing_guide', label: 'Contributing Guide' },
  ];

  return (
    <div className="space-y-8">
      <h2 className="text-xl font-bold text-foreground">Documentation</h2>
      {sections.map(
        ({ key, label }) =>
          docs[key as keyof typeof docs] && (
            <section key={key}>
              <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-3">{label}</h3>
              <div className="panel rounded-lg p-4">
                <pre className="text-sm whitespace-pre-wrap leading-relaxed text-foreground/80 font-sans">
                  {docs[key as keyof typeof docs]}
                </pre>
              </div>
            </section>
          )
      )}
    </div>
  );
}
