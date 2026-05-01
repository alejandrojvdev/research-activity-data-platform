import { useEffect, useState } from "react";

import { fetchReportsSummary, type ReportsSummary } from "../api/client";
import { ChartHeading } from "../components/ChartHeading";
import { DataTable } from "../components/DataTable";
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
import { SimpleBarChart } from "../components/SimpleBarChart";
import { CHART_PRIMARY, CHART_SECONDARY } from "../utils/chartTheme";
import { formatDecimal, formatPercent, percentValue, yearSpanLabel } from "../utils/dashboardMetrics";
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
  const totalReports = data?.metrics.total_reports ?? 0;
  const totalAuthorLinks = (data?.rows ?? []).reduce((acc, row) => acc + row.author_count, 0);
  const averageAuthors = totalReports ? totalAuthorLinks / totalReports : 0;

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
          {
            label: "Informes",
            value: totalReports,
            detail: yearSpanLabel(data?.year_stats ?? []),
            icon: "file",
            tone: "blue",
          },
          {
            label: "Autores únicos",
            value: data?.metrics.unique_authors,
            detail: `${formatDecimal(averageAuthors)} autores por informe`,
            icon: "users",
            tone: "green",
          },
          {
            label: "Coautoría",
            value: formatPercent(collaborativeReports, totalReports),
            detail: `${collaborativeReports} informes colaborativos`,
            icon: "link",
            tone: "cyan",
            progress: percentValue(collaborativeReports, totalReports),
          },
          {
            label: "Años activos",
            value: data?.metrics.active_years,
            detail: "Cobertura temporal",
            icon: "calendar",
            tone: "violet",
          },
          {
            label: "Último año",
            value: data?.metrics.latest_year ?? "-",
            detail: "Informe más reciente",
            icon: "activity",
            tone: "amber",
          },
          {
            label: "Autoría total",
            value: totalAuthorLinks,
            detail: "Vínculos autor-informe",
            icon: "chart",
            tone: "slate",
          },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <ChartHeading
            title="Informes por año"
            description="Muestra la evolución anual de los informes registrados."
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
            description="Identifica a los autores con mayor presencia en informes."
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
