type MetricCard = {
  label: string;
  value: string | number | null | undefined;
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

export function MetricCards({ items }: MetricCardsProps) {
  // Componente de presentación simple para KPIs reutilizable en todas las pestañas.
  return (
    <section className="metrics-grid" aria-label="Indicadores clave">
      {items.map((item) => (
        <article key={item.label} className="metric-card">
          <p>{item.label}</p>
          <strong>{formatValue(item.value)}</strong>
        </article>
      ))}
    </section>
  );
}
