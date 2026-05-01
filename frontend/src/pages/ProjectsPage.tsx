import { useEffect, useState } from "react";

import { fetchProjectsSummary, type ProjectsSummary } from "../api/client";
import { ChartHeading } from "../components/ChartHeading";
import { DataTable } from "../components/DataTable";
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
import { SimpleBarChart } from "../components/SimpleBarChart";
import { CHART_PRIMARY, CHART_SECONDARY } from "../utils/chartTheme";
import { formatCurrencyCompact, formatPercent, percentValue, safeNumber, yearSpanLabel } from "../utils/dashboardMetrics";
import { formatDate, formatText } from "../utils/formatters";

export function ProjectsPage() {
  // Vista de proyectos: actividad, financiadores y detalle tabular.
  const [data, setData] = useState<ProjectsSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const summary = await fetchProjectsSummary();
        if (!cancelled) {
          setData(summary);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudo cargar la pestaña de proyectos");
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const totalProjects = data?.metrics.total_projects ?? 0;
  const activeProjects = data?.metrics.active_projects ?? 0;
  const totalFunding = (data?.rows ?? []).reduce((acc, row) => acc + safeNumber(row.financiacion), 0);
  const researcherLinks = (data?.rows ?? []).reduce((acc, row) => acc + row.researchers, 0);
  const fundedProjects = (data?.rows ?? []).filter((row) => safeNumber(row.financiacion) > 0).length;

  return (
    <section className="dashboard-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Proyectos</p>
          <h2>Cartera, actividad vigente y financiación</h2>
        </div>
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          {
            label: "Proyectos",
            value: totalProjects,
            detail: yearSpanLabel(data?.start_years ?? []),
            icon: "database",
            tone: "blue",
          },
          {
            label: "Activos hoy",
            value: formatPercent(activeProjects, totalProjects),
            detail: `${activeProjects} proyectos vigentes`,
            icon: "activity",
            tone: "green",
            progress: percentValue(activeProjects, totalProjects),
          },
          {
            label: "Financiación",
            value: formatCurrencyCompact(totalFunding),
            detail: `${fundedProjects} proyectos con importe`,
            icon: "money",
            tone: "amber",
          },
          {
            label: "Financiadores",
            value: data?.metrics.funders,
            detail: "Entidades distintas",
            icon: "layers",
            tone: "cyan",
          },
          {
            label: "Participación",
            value: researcherLinks,
            detail: "Vínculos investigador-proyecto",
            icon: "users",
            tone: "violet",
          },
          {
            label: "Cobertura importe",
            value: formatPercent(fundedProjects, totalProjects),
            detail: "Proyectos con financiación registrada",
            icon: "percent",
            tone: "slate",
            progress: percentValue(fundedProjects, totalProjects),
          },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <ChartHeading
            title="Altas por año de inicio"
            description="Muestra la evolución anual de inicio de proyectos."
          />
          <SimpleBarChart
            data={data?.start_years ?? []}
            xKey="year"
            yKey="total"
            color={CHART_PRIMARY}
            seriesName="Proyectos"
            xAxisLabel="Año de inicio"
            yAxisLabel="N.º de proyectos"
          />
        </article>

        <article className="card chart-card">
          <ChartHeading
            title="Financiadores principales"
            description="Identifica las entidades financiadoras con más proyectos asociados."
          />
          <HorizontalBarChart
            data={(data?.funders ?? []).slice(0, 8)}
            labelKey="entidad_financiadora"
            valueKey="total"
            color={CHART_SECONDARY}
            seriesName="Proyectos"
            xAxisLabel="N.º de proyectos"
            yAxisLabel="Financiador"
            labelWidth={220}
          />
        </article>
      </div>

      <DataTable
        title="Detalle de proyectos"
        rows={data?.rows ?? []}
        columns={[
          { key: "code", label: "Código", render: (row) => row.codigo },
          { key: "title", label: "Título", render: (row) => row.titulo_proyecto },
          { key: "funder", label: "Financiador", render: (row) => formatText(row.entidad_financiadora) },
          { key: "start", label: "Inicio", render: (row) => formatDate(row.fecha_inicio) },
          { key: "end", label: "Fin", render: (row) => formatDate(row.fecha_fin) },
          { key: "researchers", label: "Investigadores", render: (row) => row.researchers },
        ]}
      />
    </section>
  );
}
