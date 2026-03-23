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

import { DataTable } from "../components/DataTable";
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
import {
  type Publication,
  type PublicationsSummary,
  deletePublication,
  fetchPublicationsSummary,
} from "../api/client";
import { formatText } from "../utils/formatters";

const PIE_COLORS = ["#b13c2e", "#d8852f", "#214f87", "#3a7d6f", "#8862b5", "#bc4c7b"];

type PublicationsPageProps = {
  refreshToken?: number;
};

export function PublicationsPage({ refreshToken = 0 }: PublicationsPageProps) {
  const [data, setData] = useState<PublicationsSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [selectedPublicationId, setSelectedPublicationId] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const summary = await fetchPublicationsSummary();
        if (cancelled) {
          return;
        }
        setData(summary);
        setError(null);
        if (selectedPublicationId !== null && !summary.rows.some((row) => row.id === selectedPublicationId)) {
          setSelectedPublicationId(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudieron cargar las publicaciones");
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, [refreshToken]);

  async function handleDelete(row: Publication) {
    const confirmed = window.confirm(`Se eliminará la publicación "${row.titulo_publicacion}". ¿Deseas continuar?`);
    if (!confirmed) {
      return;
    }

    setDeletingId(row.id);
    try {
      await deletePublication(row.id);
      const summary = await fetchPublicationsSummary();
      setData(summary);
      setSelectedPublicationId(null);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo eliminar la publicación");
    } finally {
      setDeletingId(null);
    }
  }

  const rows = data?.rows ?? [];
  const metrics = data?.metrics;
  const selectedRow = rows.find((row) => row.id === selectedPublicationId) ?? null;
  const publicationYearSeries = (data?.year_stats ?? []).map((entry) => ({
    ...entry,
    yearLabel: String(entry.year),
  }));

  return (
    <section className="dashboard-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Publicaciones</p>
          <h2>Producción científica y trazabilidad editorial</h2>
        </div>
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          { label: "Total", value: metrics?.total_publications },
          { label: "Con DOI", value: metrics?.with_doi },
          { label: "Con ISBN", value: metrics?.with_isbn },
          { label: "Con editorial", value: metrics?.with_editorial },
          { label: "Tipos distintos", value: metrics?.publication_types },
          { label: "Último año", value: metrics?.latest_year },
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
                <Pie data={data?.type_stats ?? []} dataKey="total" nameKey="tipo_publicacion" innerRadius={58} outerRadius={92}>
                  {(data?.type_stats ?? []).map((entry, index) => (
                    <Cell key={entry.tipo_publicacion} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <ul className="legend-list">
              {(data?.type_stats ?? []).map((entry, index) => (
                <li key={entry.tipo_publicacion}>
                  <span className="legend-dot" style={{ backgroundColor: PIE_COLORS[index % PIE_COLORS.length] }} />
                  <span className="legend-label">{entry.tipo_publicacion}</span>
                  <strong className="legend-value">{entry.total}</strong>
                </li>
              ))}
            </ul>
          </div>
        </article>

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Evolución anual del número de publicaciones</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={publicationYearSeries} margin={{ top: 8, right: 12, left: 0, bottom: 16 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="yearLabel" interval="preserveStartEnd" tickMargin={8} minTickGap={12} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" fill="#214f87" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Autores más frecuentes</h2>
          </div>
          <HorizontalBarChart
            data={data?.author_stats ?? []}
            labelKey="nombre"
            valueKey="total"
            color="#b13c2e"
            labelWidth={220}
            rowHeight={38}
          />
        </article>

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Publicaciones por editorial</h2>
          </div>
          <HorizontalBarChart data={data?.editorial_stats ?? []} labelKey="editorial" valueKey="total" color="#3a7d6f" />
        </article>
      </div>

      <DataTable
        title="Detalle de publicaciones"
        rows={rows}
        actions={
          <button
            className="danger-button"
            type="button"
            disabled={!selectedRow || deletingId !== null}
            onClick={() => {
              if (selectedRow) {
                void handleDelete(selectedRow);
              }
            }}
          >
            {deletingId !== null ? "Eliminando..." : "Eliminar registro seleccionado"}
          </button>
        }
        columns={[
          {
            key: "title",
            label: "Título",
            render: (row) => (
              <button
                className={row.id === selectedPublicationId ? "row-selector active" : "row-selector"}
                type="button"
                onClick={() => setSelectedPublicationId((current) => (current === row.id ? null : row.id))}
              >
                {row.titulo_publicacion}
              </button>
            ),
          },
          { key: "type", label: "Tipo", render: (row) => row.tipo_publicacion },
          { key: "year", label: "Año", render: (row) => row.anio ?? "-" },
          { key: "authors", label: "Autores", render: (row) => formatText(row.autores) },
          { key: "editorial", label: "Editorial", render: (row) => formatText(row.editorial) },
          { key: "doi", label: "DOI", render: (row) => formatText(row.doi) },
        ]}
      />
    </section>
  );
}
