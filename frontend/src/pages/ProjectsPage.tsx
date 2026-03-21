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
import { MetricCards } from "../components/MetricCards";
import { formatDate, formatText } from "../utils/formatters";

export function ProjectsPage() {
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
          <h2>Cartera vigente y trazabilidad de financiación</h2>
        </div>
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          { label: "Total proyectos", value: data?.metrics.total_projects },
          { label: "Activos hoy", value: data?.metrics.active_projects },
          { label: "Financiadores", value: data?.metrics.funders },
          { label: "Primer inicio", value: formatDate(data?.metrics.first_start) },
          { label: "Último fin", value: formatDate(data?.metrics.last_end) },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <div className="card-heading">
            <h2>Altas por año de inicio</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.start_years ?? []}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="year" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" fill="#214f87" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Financiadores</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={(data?.funders ?? []).slice(0, 8)} layout="vertical" margin={{ left: 12, right: 12 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" allowDecimals={false} />
                <YAxis type="category" dataKey="entidad_financiadora" width={180} />
                <Tooltip />
                <Bar dataKey="total" fill="#d8852f" radius={[0, 8, 8, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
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
