import type { ResultSource } from "../lib/api";

interface SourceBadgeProps {
  source: ResultSource;
}

export function SourceBadge({ source }: SourceBadgeProps) {
  return (
    <div className={`source-block source-${source.kind}`}>
      <span className="status-pill">{source.label}</span>
      {source.kind === "fallback" && source.message && (
        <p className="fallback-notice" role="alert">
          {source.message}
        </p>
      )}
    </div>
  );
}
