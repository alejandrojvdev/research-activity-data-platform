import { useEffect, useState } from "react";

import { fetchAwardsSummary, type AwardsSummary } from "../api/client";
import { ChartHeading } from "../components/ChartHeading";
import { DataTable } from "../components/DataTable";
import { DonutChart } from "../components/DonutChart";
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
import { SimpleBarChart } from "../components/SimpleBarChart";
import { CHART_PRIMARY, CHART_SECONDARY } from "../utils/chartTheme";
import { formatText } from "../utils/formatters";

export function AwardsPage() {
  // Vista de premios centrada en recurrencia por año, tipo y personas reconocidas.
  const [data, setData] = useState<AwardsSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const summary = await fetchAwardsSummary();
        if (!cancelled) {
          setData(summary);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudo cargar la pestaña de premios");
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <section className="dashboard-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Premios</p>
          <h2>Reconocimiento externo y perfiles premiados</h2>
        </div>
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          { label: "Premios", value: data?.metrics.total_awards },
          { label: "Personas reconocidas", value: data?.metrics.people_recognized },
          { label: "Tipos de premio", value: data?.type_stats.length ?? 0 },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <ChartHeading
            title="Premios por año"
            description="Muestra la evolución anual de premios registrados. El eje horizontal indica el año y el eje vertical el número de premios."
          />
          <SimpleBarChart
            data={data?.year_stats ?? []}
            xKey="year"
            yKey="total"
            color={CHART_PRIMARY}
            seriesName="Premios"
            xAxisLabel="Año"
            yAxisLabel="N.º de premios"
          />
        </article>

        <article className="card chart-card">
          <ChartHeading
            title="Tipo de premio"
            description="Distribuye los premios por tipología. La leyenda permite comparar el volumen registrado en cada tipo de premio."
          />
          <DonutChart data={data?.type_stats ?? []} nameKey="tipo_premio" valueKey="total" seriesName="Premios" />
        </article>

        <article className="card chart-card full-span">
          <ChartHeading
            title="Personas premiadas con mayor recurrencia"
            description="Ordena las personas con más premios asociados. El eje horizontal muestra el total de premios y el eje vertical la persona reconocida."
          />
          <HorizontalBarChart
            data={data?.people_stats ?? []}
            labelKey="nombre"
            valueKey="total"
            color={CHART_SECONDARY}
            seriesName="Premios"
            xAxisLabel="N.º de premios"
            yAxisLabel="Persona"
          />
        </article>
      </div>

      <DataTable
        title="Detalle de premios"
        rows={data?.rows ?? []}
        columns={[
          { key: "title", label: "Título", render: (row) => formatText(row.titulo) },
          { key: "year", label: "Año", render: (row) => row.anio ?? "-" },
          { key: "type", label: "Tipo", render: (row) => row.tipo_premio },
          { key: "call", label: "Convocatoria", render: (row) => formatText(row.convocatoria) },
          { key: "category", label: "Categoría", render: (row) => formatText(row.categoria) },
          { key: "people", label: "Personal", render: (row) => formatText(row.personal) },
        ]}
      />
    </section>
  );
}
