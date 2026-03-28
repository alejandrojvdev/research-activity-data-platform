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

import { fetchPeopleSummary, type PeopleSummary } from "../api/client";
import { DataTable } from "../components/DataTable";
import { MetricCards } from "../components/MetricCards";

export function AuthorsPage() {
  const [data, setData] = useState<PeopleSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setLoading(true);
      try {
        const summary = await fetchPeopleSummary();
        if (!cancelled) {
          setData(summary);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudo cargar la pestaña de autores");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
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
          <p className="eyebrow">Autores</p>
          <h2>Personal investigador y presencia por dominio</h2>
        </div>
        {loading ? <p className="inline-loading">Cargando autores...</p> : null}
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          { label: "Personas totales", value: data?.metrics.total_people },
          { label: "Con publicaciones", value: data?.metrics.with_publications },
          { label: "Con proyectos", value: data?.metrics.with_projects },
          { label: "Con informes", value: data?.metrics.with_reports },
          { label: "Con propiedad", value: data?.metrics.with_properties },
          { label: "Multidominio", value: data?.metrics.multi_domain_people },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <div className="card-heading">
            <h2>Presencia por dominio</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.domain_presence ?? []}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="domain" angle={-15} textAnchor="end" height={70} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="people" fill="#214f87" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Intensidad de cruce entre dominios</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.domain_mix ?? []}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="active_domains" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total_people" fill="#3a7d6f" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>
      </div>

      <DataTable
        title="Detalle de autores y contribuciones"
        rows={data?.rows ?? []}
        columns={[
          { key: "name", label: "Nombre", render: (row) => row.nombre },
          { key: "pubs", label: "Publicaciones", render: (row) => row.publications },
          { key: "projects", label: "Proyectos", render: (row) => row.projects },
          { key: "reports", label: "Informes", render: (row) => row.reports },
          { key: "property", label: "Patentes y marcas", render: (row) => row.properties },
          { key: "awards", label: "Premios", render: (row) => row.awards },
          { key: "total", label: "Total", render: (row) => row.total_contributions },
        ]}
      />
    </section>
  );
}
