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

import { fetchAwardsSummary, type AwardsSummary } from "../api/client";
import { DataTable } from "../components/DataTable";
import { MetricCards } from "../components/MetricCards";
import { formatText } from "../utils/formatters";

const PIE_COLORS = ["#214f87", "#3a7d6f", "#d8852f", "#b13c2e"];

export function AwardsPage() {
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
          { label: "Recibidos", value: data?.metrics.received_awards },
          { label: "Otorgados", value: data?.metrics.granted_awards },
          { label: "Primer año", value: data?.metrics.first_year },
          { label: "Último año", value: data?.metrics.latest_year },
          { label: "Personas reconocidas", value: data?.metrics.people_recognized },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <div className="card-heading">
            <h2>Premios por año</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.year_stats ?? []}>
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
            <h2>Tipo de premio</h2>
          </div>
          <div className="chart-area pie-layout">
            <ResponsiveContainer width="55%" height={280}>
              <PieChart>
                <Pie data={data?.type_stats ?? []} dataKey="total" nameKey="tipo_premio" innerRadius={58} outerRadius={92}>
                  {(data?.type_stats ?? []).map((entry, index) => (
                    <Cell key={entry.tipo_premio} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <ul className="legend-list">
              {(data?.type_stats ?? []).map((entry, index) => (
                <li key={entry.tipo_premio}>
                  <span className="legend-dot" style={{ backgroundColor: PIE_COLORS[index % PIE_COLORS.length] }} />
                  <span className="legend-label">{entry.tipo_premio}</span>
                  <strong className="legend-value">{entry.total}</strong>
                </li>
              ))}
            </ul>
          </div>
        </article>

        <article className="card chart-card full-span">
          <div className="card-heading">
            <h2>Personas premiadas con mayor recurrencia</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={data?.people_stats ?? []} layout="vertical" margin={{ left: 12, right: 12 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" allowDecimals={false} />
                <YAxis type="category" dataKey="nombre" width={180} />
                <Tooltip />
                <Bar dataKey="total" fill="#b13c2e" radius={[0, 8, 8, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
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
