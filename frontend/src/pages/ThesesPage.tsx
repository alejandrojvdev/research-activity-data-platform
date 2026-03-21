import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { fetchThesesSummary, type ThesesSummary } from "../api/client";
import { DataTable } from "../components/DataTable";
import { MetricCards } from "../components/MetricCards";
import { formatDate, formatText, truncate } from "../utils/formatters";

const PIE_COLORS = ["#214f87", "#3a7d6f", "#d8852f", "#b13c2e"];

export function ThesesPage() {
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
          { label: "Trabajos", value: data?.metrics.total_theses },
          { label: "Tipos", value: data?.metrics.thesis_types },
          { label: "Con tutor", value: data?.metrics.with_tutor },
          { label: "Primera defensa", value: formatDate(data?.metrics.first_defense) },
          { label: "Última defensa", value: formatDate(data?.metrics.latest_defense) },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <div className="card-heading">
            <h2>Distribución por tipo</h2>
          </div>
          <div className="chart-area pie-layout">
            <ResponsiveContainer width="55%" height={280}>
              <PieChart>
                <Pie data={data?.type_stats ?? []} dataKey="total" nameKey="tipo_proyecto" innerRadius={58} outerRadius={92}>
                  {(data?.type_stats ?? []).map((entry, index) => (
                    <Cell key={entry.tipo_proyecto} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <ul className="legend-list">
              {(data?.type_stats ?? []).map((entry, index) => (
                <li key={entry.tipo_proyecto}>
                  <span className="legend-dot" style={{ backgroundColor: PIE_COLORS[index % PIE_COLORS.length] }} />
                  <span className="legend-label">{entry.tipo_proyecto}</span>
                  <strong className="legend-value">{entry.total}</strong>
                </li>
              ))}
            </ul>
          </div>
        </article>

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Defensas por año</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.defense_years ?? []}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="year" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" fill="#214f87" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="card chart-card full-span">
          <div className="card-heading">
            <h2>Direcciones más frecuentes</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={data?.director_stats ?? []} layout="vertical" margin={{ left: 12, right: 12 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" allowDecimals={false} />
                <YAxis type="category" dataKey="director" width={220} />
                <Tooltip />
                <Bar dataKey="total" fill="#3a7d6f" radius={[0, 8, 8, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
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
          { key: "director", label: "Director", render: (row) => formatText(row.director) },
          { key: "desc", label: "Enlace / info", render: (row) => truncate(row.descripcion, 110) },
        ]}
      />
    </section>
  );
}
