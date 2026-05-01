import type { ReactNode } from "react";

export type MetricIcon =
  | "activity"
  | "award"
  | "book"
  | "calendar"
  | "chart"
  | "database"
  | "file"
  | "globe"
  | "layers"
  | "link"
  | "money"
  | "percent"
  | "shield"
  | "users";

type MetricTone = "blue" | "cyan" | "green" | "amber" | "red" | "violet" | "slate";

type MetricCard = {
  label: string;
  value: ReactNode;
  detail?: ReactNode;
  meta?: ReactNode;
  icon?: MetricIcon;
  tone?: MetricTone;
  progress?: number | null;
};

type MetricCardsProps = {
  items: MetricCard[];
};

function formatValue(value: MetricCard["value"]) {
  if (value === null || value === undefined || value === "") {
    return "-";
  }
  return value;
}

function clampProgress(value: number | null | undefined) {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return null;
  }
  return Math.max(0, Math.min(100, value));
}

function MetricSvg({ name }: { name: MetricIcon }) {
  const common = {
    fill: "none",
    stroke: "currentColor",
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    strokeWidth: 2,
  };

  const paths: Record<MetricIcon, ReactNode> = {
    activity: (
      <>
        <path {...common} d="M3 12h4l3-7 4 14 3-7h4" />
      </>
    ),
    award: (
      <>
        <circle {...common} cx="12" cy="8" r="4" />
        <path {...common} d="m8.8 11.1-1 7.4 4.2-2.5 4.2 2.5-1-7.4" />
      </>
    ),
    book: (
      <>
        <path {...common} d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 1 4 16.5z" />
        <path {...common} d="M4 16.5A2.5 2.5 0 0 1 6.5 14H20" />
      </>
    ),
    calendar: (
      <>
        <path {...common} d="M7 3v4M17 3v4M4 9h16" />
        <rect {...common} x="4" y="5" width="16" height="16" rx="2" />
      </>
    ),
    chart: (
      <>
        <path {...common} d="M4 19V5M4 19h16" />
        <path {...common} d="M8 15v-4M12 15V8M16 15v-7" />
      </>
    ),
    database: (
      <>
        <ellipse {...common} cx="12" cy="5" rx="7" ry="3" />
        <path {...common} d="M5 5v6c0 1.7 3.1 3 7 3s7-1.3 7-3V5" />
        <path {...common} d="M5 11v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6" />
      </>
    ),
    file: (
      <>
        <path {...common} d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z" />
        <path {...common} d="M14 3v6h6" />
      </>
    ),
    globe: (
      <>
        <circle {...common} cx="12" cy="12" r="9" />
        <path {...common} d="M3 12h18M12 3c2.4 2.6 3.6 5.6 3.6 9S14.4 18.4 12 21c-2.4-2.6-3.6-5.6-3.6-9S9.6 5.6 12 3" />
      </>
    ),
    layers: (
      <>
        <path {...common} d="m12 3 9 5-9 5-9-5z" />
        <path {...common} d="m3 13 9 5 9-5" />
      </>
    ),
    link: (
      <>
        <path {...common} d="M10 13a5 5 0 0 0 7.1 0l2-2a5 5 0 0 0-7.1-7.1l-1.1 1.1" />
        <path {...common} d="M14 11a5 5 0 0 0-7.1 0l-2 2a5 5 0 0 0 7.1 7.1l1.1-1.1" />
      </>
    ),
    money: (
      <>
        <rect {...common} x="3" y="6" width="18" height="12" rx="2" />
        <circle {...common} cx="12" cy="12" r="3" />
        <path {...common} d="M6 9h.01M18 15h.01" />
      </>
    ),
    percent: (
      <>
        <path {...common} d="m19 5-14 14" />
        <circle {...common} cx="7" cy="7" r="2" />
        <circle {...common} cx="17" cy="17" r="2" />
      </>
    ),
    shield: (
      <>
        <path {...common} d="M12 3 20 6v6c0 5-3.4 8-8 9-4.6-1-8-4-8-9V6z" />
        <path {...common} d="m9 12 2 2 4-5" />
      </>
    ),
    users: (
      <>
        <path {...common} d="M16 21v-2a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v2" />
        <circle {...common} cx="9.5" cy="7" r="4" />
        <path {...common} d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8" />
      </>
    ),
  };

  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      {paths[name]}
    </svg>
  );
}

export function MetricCards({ items }: MetricCardsProps) {
  // Componente de presentación para KPIs compactos y ricos en contexto.
  return (
    <section className="metrics-grid" aria-label="Indicadores clave">
      {items.map((item) => {
        const progress = clampProgress(item.progress);
        const tone = item.tone ?? "blue";
        return (
          <article key={item.label} className={`metric-card metric-card-${tone}`}>
            <div className="metric-card-header">
              <span className="metric-card-icon">{item.icon ? <MetricSvg name={item.icon} /> : <MetricSvg name="chart" />}</span>
              <p>{item.label}</p>
            </div>
            <div className="metric-card-main">
              <strong>{formatValue(item.value)}</strong>
              {item.meta ? <span>{item.meta}</span> : null}
            </div>
            {item.detail ? <small>{item.detail}</small> : null}
            {progress !== null ? (
              <div className="metric-progress" aria-hidden="true">
                <span style={{ width: `${progress}%` }} />
              </div>
            ) : null}
          </article>
        );
      })}
    </section>
  );
}
