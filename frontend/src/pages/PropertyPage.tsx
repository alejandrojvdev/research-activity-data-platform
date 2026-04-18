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

import { fetchPropertySummary, type PropertySummary } from "../api/client";
import { DataTable } from "../components/DataTable";
import { MetricCards } from "../components/MetricCards";
import { CHART_PALETTE, CHART_PRIMARY, CHART_TERTIARY } from "../utils/chartTheme";
import { formatDate, formatText, truncate } from "../utils/formatters";

const PIE_COLORS = CHART_PALETTE;

export function PropertyPage() {
  // Combina patentes/software y registros de marca, que comparten dominio en la UI.
  const [data, setData] = useState<PropertySummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const summary = await fetchPropertySummary();
        if (!cancelled) {
          setData(summary);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudo cargar la pestana de propiedad intelectual");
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
          <p className="eyebrow">Patentes y marcas</p>
          <h2>Activos registrados, concesiones y alcance territorial</h2>
        </div>
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          { label: "Registros totales", value: data?.metrics.total_records },
          { label: "Patentes y software", value: data?.metrics.patents_and_software },
          { label: "Marcas", value: data?.metrics.trademarks },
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
                  <Pie data={data?.type_stats ?? []} dataKey="total" nameKey="tipo" innerRadius={58} outerRadius={92}>
                    {(data?.type_stats ?? []).map((entry, index) => (
                      <Cell key={entry.tipo} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <ul className="legend-list">
              {(data?.type_stats ?? []).map((entry, index) => (
                <li key={entry.tipo}>
                  <span className="legend-dot" style={{ backgroundColor: PIE_COLORS[index % PIE_COLORS.length] }} />
                  <span className="legend-label">{entry.tipo}</span>
                  <strong className="legend-value">{entry.total}</strong>
                </li>
              ))}
            </ul>
          </div>
        </article>

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Concesiones por ano</h2>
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

        <article className="card chart-card full-span">
          <div className="card-heading">
            <h2>Pais de registro</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={data?.country_stats ?? []}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="pais" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" fill={CHART_TERTIARY} radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>
      </div>

      <DataTable
        title="Patentes y registros de software"
        rows={data?.patent_rows ?? []}
        columns={[
          { key: "name", label: "Nombre", render: (row) => row.nombre },
          { key: "type", label: "Tipo", render: (row) => row.tipo },
          { key: "country", label: "Pais", render: (row) => formatText(row.pais) },
          { key: "grant", label: "Concesion", render: (row) => formatDate(row.fecha_concesion) },
          { key: "application_date", label: "Solicitud", render: (row) => formatDate(row.fecha_solicitud) },
          { key: "registry", label: "Registro", render: (row) => formatText(row.num_registro) },
          { key: "request", label: "N solicitud", render: (row) => formatText(row.num_solicitud) },
          { key: "holders", label: "Titulares", render: (row) => truncate(row.entidades_titulares, 90) },
          { key: "companies", label: "Empresas", render: (row) => truncate(row.empresas_explotadoras, 90) },
          { key: "desc", label: "Descripcion", render: (row) => truncate(row.descripcion, 110) },
        ]}
      />

      <DataTable
        title="Registros de marca"
        rows={data?.trademark_rows ?? []}
        columns={[
          { key: "name", label: "Nombre", render: (row) => row.nombre },
          { key: "type", label: "Tipo", render: (row) => row.tipo },
          { key: "date", label: "Fecha", render: (row) => formatDate(row.fecha) },
          { key: "marca", label: "Marca nacional", render: (row) => formatText(row.marca_nacional) },
        ]}
      />
    </section>
  );
}
