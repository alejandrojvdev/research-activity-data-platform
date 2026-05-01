import { useEffect, useState } from "react";

import { fetchThesesSummary, type ThesesSummary } from "../api/client";
import { ChartHeading } from "../components/ChartHeading";
import { DataTable } from "../components/DataTable";
import { DonutChart } from "../components/DonutChart";
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
import { SimpleBarChart } from "../components/SimpleBarChart";
import { CHART_PRIMARY, CHART_TERTIARY } from "../utils/chartTheme";
import { formatPercent, latestYear, percentValue, yearSpanLabel } from "../utils/dashboardMetrics";
import { formatDate, truncate } from "../utils/formatters";

export function ThesesPage() {
  // Vista de TFEs orientada a cronología, tipología y dirección académica.
  const [data, setData] = useState<ThesesSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const summary = await fetchThesesSummary();
        if (!cancelled) {
          setData(summary);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudo cargar la pestaña de TFEs");
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const totalTheses = data?.metrics.total_theses ?? 0;
  const defendedRows = (data?.rows ?? []).filter((row) => Boolean(row.fecha_defensa));
  const directedRows = (data?.rows ?? []).filter((row) => Boolean(row.director?.trim()));
  const mainType = data?.type_stats?.[0];
  const latestDefenseYear = latestYear(data?.defense_years ?? []);

  return (
    <section className="dashboard-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">TFEs</p>
          <h2>Tesis y proyectos finales con foco en dirección y cronología</h2>
        </div>
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          {
            label: "Trabajos",
            value: totalTheses,
            detail: yearSpanLabel(data?.defense_years ?? []),
            icon: "book",
            tone: "blue",
          },
          {
            label: "Directores",
            value: data?.metrics.directors,
            detail: "Personas con dirección registrada",
            icon: "users",
            tone: "green",
          },
          {
            label: "Dirección cubierta",
            value: formatPercent(directedRows.length, totalTheses),
            detail: `${directedRows.length} trabajos con director`,
            icon: "shield",
            tone: "cyan",
            progress: percentValue(directedRows.length, totalTheses),
          },
          {
            label: "Defensas fechadas",
            value: formatPercent(defendedRows.length, totalTheses),
            detail: `${defendedRows.length} registros con defensa`,
            icon: "calendar",
            tone: "violet",
            progress: percentValue(defendedRows.length, totalTheses),
          },
          {
            label: "Tipo dominante",
            value: mainType?.total ?? "-",
            detail: mainType?.tipo_proyecto ?? "Sin datos",
            icon: "layers",
            tone: "amber",
          },
          {
            label: "Última defensa",
            value: latestDefenseYear ?? "-",
            detail: `${data?.metrics.thesis_types ?? 0} tipos de trabajo`,
            icon: "activity",
            tone: "slate",
          },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <ChartHeading
            title="Distribución por tipo"
            description="Resume la composición de los TFEs por tipo de proyecto."
          />
          <DonutChart data={data?.type_stats ?? []} nameKey="tipo_proyecto" valueKey="total" seriesName="TFEs" />
        </article>

        <article className="card chart-card">
          <ChartHeading
            title="Defensas por año"
            description="Muestra la evolución anual de las defensas registradas."
          />
          <SimpleBarChart
            data={data?.defense_years ?? []}
            xKey="year"
            yKey="total"
            color={CHART_PRIMARY}
            seriesName="Defensas"
            xAxisLabel="Año"
            yAxisLabel="N.º de defensas"
          />
        </article>

        <article className="card chart-card full-span">
          <ChartHeading
            title="Directores más frecuentes"
            description="Identifica a los directores con más TFEs asociados."
          />
          <HorizontalBarChart
            data={data?.director_stats ?? []}
            labelKey="director"
            valueKey="total"
            color={CHART_TERTIARY}
            seriesName="TFEs dirigidos"
            xAxisLabel="N.º de TFEs"
            yAxisLabel="Director"
            labelWidth={240}
          />
        </article>
      </div>

      <DataTable
        title="Detalle de TFEs"
        rows={data?.rows ?? []}
        columns={[
          { key: "title", label: "Título", render: (row) => row.titulo },
          { key: "author", label: "Autor", render: (row) => row.autor },
          { key: "type", label: "Tipo", render: (row) => row.tipo_proyecto },
          { key: "defense", label: "Defensa", render: (row) => formatDate(row.fecha_defensa) },
          { key: "director", label: "Director", render: (row) => row.director || "-" },
          { key: "desc", label: "Enlace / info", render: (row) => truncate(row.descripcion, 110) },
        ]}
      />
    </section>
  );
}
