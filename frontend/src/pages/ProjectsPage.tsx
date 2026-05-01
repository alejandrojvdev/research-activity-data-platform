import { useEffect, useState } from "react";

import { fetchProjectsSummary, type ProjectsSummary } from "../api/client";
import { ChartHeading } from "../components/ChartHeading";
import { DataTable } from "../components/DataTable";
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
import { SimpleBarChart } from "../components/SimpleBarChart";
import { CHART_PRIMARY, CHART_SECONDARY } from "../utils/chartTheme";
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
          { label: "Total proyectos", value: data?.metrics.total_projects },
          { label: "Activos hoy", value: data?.metrics.active_projects },
          { label: "Financiadores", value: data?.metrics.funders },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <ChartHeading
            title="Altas por año de inicio"
            description="Muestra cuántos proyectos empiezan en cada año. El eje horizontal contiene los años de inicio y el eje vertical el número de proyectos."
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
            description="Ordena las entidades financiadoras con más proyectos asociados. El eje horizontal indica el total de proyectos y el eje vertical la entidad."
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
