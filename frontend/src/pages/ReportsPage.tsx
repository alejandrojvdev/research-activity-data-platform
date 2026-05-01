import { useEffect, useState } from "react";

import { fetchReportsSummary, type ReportsSummary } from "../api/client";
import { ChartHeading } from "../components/ChartHeading";
import { DataTable } from "../components/DataTable";
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
import { SimpleBarChart } from "../components/SimpleBarChart";
import { CHART_PRIMARY, CHART_SECONDARY } from "../utils/chartTheme";
import { truncate } from "../utils/formatters";

export function ReportsPage() {
  // Vista de informes orientada a evolución temporal y autoría.
  const [data, setData] = useState<ReportsSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const summary = await fetchReportsSummary();
        if (!cancelled) {
          setData(summary);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudo cargar la pestaña de informes");
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const collaborativeReports = (data?.rows ?? []).filter((row) => row.author_count > 1).length;
  // Esta métrica se deriva en frontend porque ya llega el detalle de autores por informe.

  return (
    <section className="dashboard-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Informes</p>
          <h2>Producción documental, evolución y autoría</h2>
        </div>
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          { label: "Informes", value: data?.metrics.total_reports },
          { label: "Autores únicos", value: data?.metrics.unique_authors },
          { label: "Con coautoría", value: collaborativeReports },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <ChartHeading
            title="Informes por año"
            description="Muestra la evolución anual de informes registrados. El eje horizontal contiene el año y el eje vertical el número de informes."
          />
          <SimpleBarChart
            data={data?.year_stats ?? []}
            xKey="year"
            yKey="total"
            color={CHART_PRIMARY}
            seriesName="Informes"
            xAxisLabel="Año"
            yAxisLabel="N.º de informes"
          />
        </article>

        <article className="card chart-card">
          <ChartHeading
            title="Autores más recurrentes"
            description="Ordena los autores con mayor presencia en informes. El eje horizontal indica el total de informes y el eje vertical el autor."
          />
          <HorizontalBarChart
            data={data?.author_stats ?? []}
            labelKey="nombre"
            valueKey="total"
            color={CHART_SECONDARY}
            seriesName="Informes"
            xAxisLabel="N.º de informes"
            yAxisLabel="Autor"
          />
        </article>
      </div>

      <DataTable
        title="Detalle de informes"
        rows={data?.rows ?? []}
        columns={[
          { key: "title", label: "Título", render: (row) => row.titulo_informe },
          { key: "year", label: "Año", render: (row) => row.anio ?? "-" },
          { key: "authors", label: "Autores", render: (row) => row.autores || "-" },
          { key: "count", label: "N.º autores", render: (row) => row.author_count },
          { key: "desc", label: "Descripción", render: (row) => truncate(row.descripcion, 140) },
        ]}
      />
    </section>
  );
}
