interface ReviewViewProps {
  data: Record<string, unknown>;
}

export function ReviewView({ data }: ReviewViewProps) {
  const review = data as {
    summary?: string;
    overall_score?: number;
    comments?: Array<{
      file_path: string;
      line_start?: number;
      line_end?: number;
      severity?: string;
      message: string;
      suggestion?: string;
    }>;
    strengths?: string[];
    weaknesses?: string[];
    security_concerns?: string[];
  };

  if (!review.summary) {
    return (
      <p className="text-sm text-muted-foreground">No code review available.</p>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-foreground">Code Review</h2>
        {review.overall_score != null && (
          <div className="text-center">
            <div className={`text-2xl font-bold ${review.overall_score >= 7 ? 'text-primary' : review.overall_score >= 4 ? 'text-yellow-500' : 'text-destructive'}`}>
              {review.overall_score.toFixed(1)}
            </div>
            <p className="text-xs text-muted-foreground">/ 10</p>
          </div>
        )}
      </div>

      {review.summary && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-2">Summary</h3>
          <p className="text-sm text-foreground/80 leading-relaxed whitespace-pre-wrap">
            {review.summary}
          </p>
        </section>
      )}

      {review.strengths && review.strengths.length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-primary font-semibold mb-2">Strengths</h3>
          <ul className="space-y-1">
            {review.strengths.map((s, i) => (
              <li key={i} className="text-sm text-foreground/80 flex items-start gap-2">
                <span className="text-primary mt-1.5 shrink-0">—</span>
                {s}
              </li>
            ))}
          </ul>
        </section>
      )}

      {review.weaknesses && review.weaknesses.length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-yellow-500 font-semibold mb-2">Weaknesses</h3>
          <ul className="space-y-1">
            {review.weaknesses.map((w, i) => (
              <li key={i} className="text-sm text-foreground/80 flex items-start gap-2">
                <span className="text-yellow-500 mt-1.5 shrink-0">—</span>
                {w}
              </li>
            ))}
          </ul>
        </section>
      )}

      {review.security_concerns && review.security_concerns.length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-destructive font-semibold mb-2">Security Concerns</h3>
          <ul className="space-y-1">
            {review.security_concerns.map((s, i) => (
              <li key={i} className="text-sm text-foreground/80 flex items-start gap-2">
                <span className="text-destructive mt-1.5 shrink-0">—</span>
                {s}
              </li>
            ))}
          </ul>
        </section>
      )}

      {review.comments && review.comments.length > 0 && (
        <section>
          <h3 className="text-xs uppercase tracking-wider text-muted-foreground font-semibold mb-3">
            Comments ({review.comments.length})
          </h3>
          <div className="space-y-3">
            {review.comments.map((c, i) => {
              const sevBorder =
                c.severity === 'critical' || c.severity === 'error'
                  ? 'border-l-destructive'
                  : c.severity === 'warning'
                    ? 'border-l-yellow-500'
                    : 'border-l-border';
              return (
                <div key={i} className={`border-l-2 ${sevBorder} pl-4 py-1`}>
                  <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1">
                    <span className="font-mono">{c.file_path}</span>
                    {c.line_start != null && (
                      <span>L{c.line_start}{c.line_end != null && c.line_end !== c.line_start ? `-${c.line_end}` : ''}</span>
                    )}
                    {c.severity && (
                      <span className="capitalize">({c.severity})</span>
                    )}
                  </div>
                  <p className="text-sm text-foreground/80">{c.message}</p>
                  {c.suggestion && (
                    <p className="text-xs text-muted-foreground mt-1">
                      Suggestion: {c.suggestion}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}
