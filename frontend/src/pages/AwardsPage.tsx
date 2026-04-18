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
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
import { CHART_PALETTE, CHART_PRIMARY, CHART_SECONDARY } from "../utils/chartTheme";
import { formatText } from "../utils/formatters";

const PIE_COLORS = CHART_PALETTE;

export function AwardsPage() {
  // Vista de premios centrada en recurrencia por ano, tipo y personas reconocidas.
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
          setError(err instanceof Error ? err.message : "No se pudo cargar la pestana de premios");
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
          { label: "Personas reconocidas", value: data?.metrics.people_recognized },
          { label: "Tipos de premio", value: data?.type_stats.length ?? 0 },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <div className="card-heading">
            <h2>Premios por ano</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.year_stats ?? []}>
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
            <h2>Tipo de premio</h2>
          </div>
          <div className="chart-area pie-layout">
            <div className="pie-chart-figure">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={data?.type_stats ?? []} dataKey="total" nameKey="tipo_premio" innerRadius={58} outerRadius={92}>
                    {(data?.type_stats ?? []).map((entry, index) => (
                      <Cell key={entry.tipo_premio} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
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
          <HorizontalBarChart data={data?.people_stats ?? []} labelKey="nombre" valueKey="total" color={CHART_SECONDARY} />
        </article>
      </div>

      <DataTable
        title="Detalle de premios"
        rows={data?.rows ?? []}
        columns={[
          { key: "title", label: "Titulo", render: (row) => formatText(row.titulo) },
          { key: "year", label: "Ano", render: (row) => row.anio ?? "-" },
          { key: "type", label: "Tipo", render: (row) => row.tipo_premio },
          { key: "call", label: "Convocatoria", render: (row) => formatText(row.convocatoria) },
          { key: "category", label: "Categoria", render: (row) => formatText(row.categoria) },
          { key: "people", label: "Personal", render: (row) => formatText(row.personal) },
        ]}
      />
    </section>
  );
}
