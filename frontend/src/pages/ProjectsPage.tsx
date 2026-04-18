import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { fetchProjectsSummary, type ProjectsSummary } from "../api/client";
import { DataTable } from "../components/DataTable";
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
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
          setError(err instanceof Error ? err.message : "No se pudo cargar la pestana de proyectos");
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
          <h2>Cartera, actividad vigente y financiacion</h2>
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
          <div className="card-heading">
            <h2>Altas por ano de inicio</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.start_years ?? []}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="year" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" fill={CHART_PRIMARY} radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Financiadores principales</h2>
          </div>
          <HorizontalBarChart
            data={(data?.funders ?? []).slice(0, 8)}
            labelKey="entidad_financiadora"
            valueKey="total"
            color={CHART_SECONDARY}
            labelWidth={220}
          />
        </article>
      </div>

      <DataTable
        title="Detalle de proyectos"
        rows={data?.rows ?? []}
        columns={[
          { key: "code", label: "Codigo", render: (row) => row.codigo },
          { key: "title", label: "Titulo", render: (row) => row.titulo_proyecto },
          { key: "funder", label: "Financiador", render: (row) => formatText(row.entidad_financiadora) },
          { key: "start", label: "Inicio", render: (row) => formatDate(row.fecha_inicio) },
          { key: "end", label: "Fin", render: (row) => formatDate(row.fecha_fin) },
          { key: "researchers", label: "Investigadores", render: (row) => row.researchers },
        ]}
      />
    </section>
  );
}
