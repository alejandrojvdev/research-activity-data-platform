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

import { fetchEngagementSummary, type EngagementSummary } from "../api/client";
import { DataTable } from "../components/DataTable";
import { MetricCards } from "../components/MetricCards";
import { formatDate, formatText } from "../utils/formatters";

const PIE_COLORS = ["#214f87", "#3a7d6f", "#d8852f", "#b13c2e", "#8862b5", "#bc4c7b"];

export function EngagementPage() {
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

  return (
    <section className="dashboard-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Divulgación y formación</p>
          <h2>Actividad pública, formativa y presencia institucional</h2>
        </div>
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          { label: "Divulgación", value: data?.metrics.outreach_total },
          { label: "Formación", value: data?.metrics.training_total },
          { label: "Actividades", value: data?.metrics.total_activities },
          { label: "Organizadores", value: data?.metrics.outreach_organizers },
          { label: "Entidades formativas", value: data?.metrics.training_hosts },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <div className="card-heading">
            <h2>Divulgación por año</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.outreach_years ?? []}>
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
            <h2>Tipos de divulgación</h2>
          </div>
          <div className="chart-area pie-layout">
            <ResponsiveContainer width="55%" height={280}>
              <PieChart>
                <Pie data={data?.outreach_types ?? []} dataKey="total" nameKey="tipo_actividad" innerRadius={58} outerRadius={92}>
                  {(data?.outreach_types ?? []).map((entry, index) => (
                    <Cell key={entry.tipo_actividad} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <ul className="legend-list">
              {(data?.outreach_types ?? []).map((entry, index) => (
                <li key={entry.tipo_actividad}>
                  <span className="legend-dot" style={{ backgroundColor: PIE_COLORS[index % PIE_COLORS.length] }} />
                  <span className="legend-label">{entry.tipo_actividad}</span>
                  <strong className="legend-value">{entry.total}</strong>
                </li>
              ))}
            </ul>
          </div>
        </article>

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Tipo de impacto</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.outreach_impacts ?? []}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="tipo_impacto" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" fill="#3a7d6f" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Ambito geografico</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.outreach_scopes ?? []}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="ambito_geografico" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" fill="#8862b5" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Formación por ubicación</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.training_locations ?? []}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="ubicacion" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" fill="#d8852f" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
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
          { key: "scope", label: "Ambito", render: (row) => formatText(row.ambito_geografico) },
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
