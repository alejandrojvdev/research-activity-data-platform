import { useEffect, useState } from "react";

import { fetchEngagementSummary, type EngagementSummary } from "../api/client";
import { ChartHeading } from "../components/ChartHeading";
import { DataTable } from "../components/DataTable";
import { DonutChart } from "../components/DonutChart";
import { MetricCards } from "../components/MetricCards";
import { SimpleBarChart } from "../components/SimpleBarChart";
import { CHART_PRIMARY, CHART_TERTIARY } from "../utils/chartTheme";
import { formatPercent, latestYear, percentValue } from "../utils/dashboardMetrics";
import { formatDate, formatText } from "../utils/formatters";

export function EngagementPage() {
  // Une divulgación y formación porque en backend y frontend se presentan como un bloque.
  const [data, setData] = useState<EngagementSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const summary = await fetchEngagementSummary();
        if (!cancelled) {
          setData(summary);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudo cargar la pestaña de divulgación y formación");
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const totalActivities = data?.metrics.total_activities ?? 0;
  const outreachTotal = data?.metrics.outreach_total ?? 0;
  const trainingTotal = data?.metrics.training_total ?? 0;
  const organizationTotal = (data?.metrics.outreach_organizers ?? 0) + (data?.metrics.training_hosts ?? 0);
  const latestOutreachYear = latestYear(data?.outreach_years ?? []);
  const mainImpact = data?.outreach_impacts?.[0]?.tipo_impacto || data?.outreach_scopes?.[0]?.ambito_geografico || "-";

  return (
    <section className="dashboard-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Divulgación y formación</p>
          <h2>Actividad de divulgación por tipo, impacto y evolución</h2>
        </div>
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          {
            label: "Actividades",
            value: totalActivities,
            detail: "Divulgación y formación",
            icon: "activity",
            tone: "blue",
          },
          {
            label: "Divulgación",
            value: formatPercent(outreachTotal, totalActivities),
            detail: `${outreachTotal} actividades`,
            icon: "globe",
            tone: "cyan",
            progress: percentValue(outreachTotal, totalActivities),
          },
          {
            label: "Formación",
            value: formatPercent(trainingTotal, totalActivities),
            detail: `${trainingTotal} actividades`,
            icon: "book",
            tone: "green",
            progress: percentValue(trainingTotal, totalActivities),
          },
          {
            label: "Organizaciones",
            value: organizationTotal,
            detail: "Entidades organizadoras y acogedoras",
            icon: "layers",
            tone: "violet",
          },
          {
            label: "Último año",
            value: latestOutreachYear ?? "-",
            detail: `${(data?.outreach_years ?? []).length} años con divulgación`,
            icon: "calendar",
            tone: "amber",
          },
          {
            label: "Impacto principal",
            value: mainImpact,
            detail: "Categoría más frecuente",
            icon: "chart",
            tone: "slate",
          },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <ChartHeading
            title="Divulgación por año"
            description="Muestra la evolución anual de las actividades de divulgación."
          />
          <SimpleBarChart
            data={data?.outreach_years ?? []}
            xKey="year"
            yKey="total"
            color={CHART_PRIMARY}
            seriesName="Actividades"
            xAxisLabel="Año"
            yAxisLabel="N.º de actividades"
          />
        </article>

        <article className="card chart-card">
          <ChartHeading
            title="Tipos de divulgación"
            description="Resume la distribución de actividades de divulgación por tipo."
          />
          <DonutChart
            data={data?.outreach_types ?? []}
            nameKey="tipo_actividad"
            valueKey="total"
            seriesName="Actividades"
          />
        </article>

        <article className="card chart-card full-span">
          <ChartHeading
            title="Tipo de impacto"
            description="Compara los tipos de impacto asociados a las actividades registradas."
          />
          <SimpleBarChart
            data={data?.outreach_impacts ?? []}
            xKey="tipo_impacto"
            yKey="total"
            color={CHART_TERTIARY}
            seriesName="Actividades"
            xAxisLabel="Tipo de impacto"
            yAxisLabel="N.º de actividades"
            height={320}
          />
        </article>
      </div>

      <DataTable
        title="Detalle de actividades de divulgación"
        rows={data?.outreach_rows ?? []}
        columns={[
          { key: "title", label: "Título", render: (row) => row.titulo_actividad },
          { key: "date", label: "Fecha", render: (row) => formatDate(row.fecha_celebracion) },
          { key: "type", label: "Tipo", render: (row) => row.tipo_actividad },
          { key: "impact", label: "Impacto", render: (row) => formatText(row.tipo_impacto) },
          { key: "scope", label: "Ámbito", render: (row) => formatText(row.ambito_geografico) },
          { key: "entity", label: "Entidad", render: (row) => formatText(row.entidad_organizadora) },
        ]}
      />

      <DataTable
        title="Detalle de actividades de formación"
        rows={data?.training_rows ?? []}
        columns={[
          { key: "title", label: "Título", render: (row) => row.titulo },
          { key: "type", label: "Tipo", render: (row) => row.tipo_formacion },
          { key: "start", label: "Inicio", render: (row) => formatDate(row.fecha_inicio) },
          { key: "end", label: "Fin", render: (row) => formatDate(row.fecha_fin) },
          { key: "host", label: "Entidad", render: (row) => formatText(row.entidad_acogedora) },
          { key: "location", label: "Ubicación", render: (row) => formatText(row.ubicacion) },
        ]}
      />
    </section>
  );
}
