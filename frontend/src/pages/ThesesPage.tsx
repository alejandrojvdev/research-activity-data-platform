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
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
import { CHART_PALETTE, CHART_PRIMARY, CHART_TERTIARY } from "../utils/chartTheme";
import { formatDate, truncate } from "../utils/formatters";

const PIE_COLORS = CHART_PALETTE;

export function ThesesPage() {
  // Vista de TFEs orientada a cronologia, tipologia y direccion academica.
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
          setError(err instanceof Error ? err.message : "No se pudo cargar la pestana de TFEs");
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
          <h2>Tesis y proyectos finales con foco en direccion y cronologia</h2>
        </div>
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          { label: "Trabajos", value: data?.metrics.total_theses },
          { label: "Tipos", value: data?.metrics.thesis_types },
          { label: "Direcciones", value: data?.metrics.directors },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <div className="card-heading">
            <h2>Distribucion por tipo</h2>
          </div>
          <div className="chart-area pie-layout">
            <div className="pie-chart-figure">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={data?.type_stats ?? []} dataKey="total" nameKey="tipo_proyecto" innerRadius={58} outerRadius={92}>
                    {(data?.type_stats ?? []).map((entry, index) => (
                      <Cell key={entry.tipo_proyecto} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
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
            <h2>Defensas por ano</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.defense_years ?? []}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="year" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" fill={CHART_PRIMARY} radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="card chart-card full-span">
          <div className="card-heading">
            <h2>Direcciones mas frecuentes</h2>
          </div>
          <HorizontalBarChart
            data={data?.director_stats ?? []}
            labelKey="director"
            valueKey="total"
            color={CHART_TERTIARY}
            labelWidth={240}
          />
        </article>
      </div>

      <DataTable
        title="Detalle de TFEs"
        rows={data?.rows ?? []}
        columns={[
          { key: "title", label: "Titulo", render: (row) => row.titulo },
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
