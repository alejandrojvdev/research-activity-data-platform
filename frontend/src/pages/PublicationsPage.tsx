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

import {
  type Publication,
  type PublicationTypeStat,
  type PublicationYearStat,
  deletePublication,
  fetchPublications,
  fetchPublicationTypeStats,
  fetchPublicationYearStats,
} from "../api/client";

const PIE_COLORS = ["#b13c2e", "#d8852f", "#214f87", "#3a7d6f", "#8862b5", "#bc4c7b"];

type PublicationsPageProps = {
  refreshToken?: number;
};

export function PublicationsPage({ refreshToken = 0 }: PublicationsPageProps) {
  const [rows, setRows] = useState<Publication[]>([]);
  const [types, setTypes] = useState<PublicationTypeStat[]>([]);
  const [years, setYears] = useState<PublicationYearStat[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [selectedPublicationId, setSelectedPublicationId] = useState<number | null>(null);

  async function loadDashboard() {
    const [publications, typeStats, yearStats] = await Promise.all([
      fetchPublications(),
      fetchPublicationTypeStats(),
      fetchPublicationYearStats(),
    ]);
    setRows(publications);
    setTypes(typeStats);
    setYears(yearStats);
    if (selectedPublicationId !== null && !publications.some((row) => row.id === selectedPublicationId)) {
      setSelectedPublicationId(null);
    }
  }

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const [publications, typeStats, yearStats] = await Promise.all([
          fetchPublications(),
          fetchPublicationTypeStats(),
          fetchPublicationYearStats(),
        ]);
        if (cancelled) {
          return;
        }
        setRows(publications);
        setTypes(typeStats);
        setYears(yearStats);
        setError(null);
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudieron cargar las publicaciones");
        }
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [refreshToken]);

  async function handleDelete(row: Publication) {
    const confirmed = window.confirm(
      `Se eliminará la publicación "${row.titulo_publicacion}". ¿Deseas continuar?`,
    );
    if (!confirmed) {
      return;
    }

    setDeletingId(row.id);
    setError(null);
    try {
      await deletePublication(row.id);
      setSelectedPublicationId(null);
      await loadDashboard();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo eliminar la publicación");
    } finally {
      setDeletingId(null);
    }
  }

  const selectedRow = rows.find((row) => row.id === selectedPublicationId) ?? null;

  function toggleSelection(publicationId: number) {
    setSelectedPublicationId((current) => (current === publicationId ? null : publicationId));
  }

  return (
    <section className="publications-grid">
      <article className="card table-card">
        <div className="card-heading">
          <h2>Tabla de publicaciones</h2>
          {error ? <p className="inline-error">{error}</p> : null}
        </div>
        <div className="table-toolbar">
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
            {deletingId !== null ? "Eliminando..." : "Eliminar registro"}
          </button>
        </div>
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Título</th>
                <th>Tipo</th>
                <th>Año</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr
                  key={row.id}
                  className={row.id === selectedPublicationId ? "table-row-selected" : undefined}
                  onClick={() => toggleSelection(row.id)}
                >
                  <td>{row.titulo_publicacion}</td>
                  <td>{row.tipo_publicacion}</td>
                  <td>{row.anio ?? "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>

      <article className="card pie-card">
        <div className="card-heading">
          <h2>Distribución de publicaciones por tipo</h2>
        </div>
        <div className="chart-area pie-layout">
          <ResponsiveContainer width="55%" height={280}>
            <PieChart>
              <Pie data={types} dataKey="total" nameKey="tipo_publicacion" innerRadius={58} outerRadius={92}>
                {types.map((entry, index) => (
                  <Cell key={entry.tipo_publicacion} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
          <ul className="legend-list">
            {types.map((entry, index) => (
              <li key={entry.tipo_publicacion}>
                <span className="legend-dot" style={{ backgroundColor: PIE_COLORS[index % PIE_COLORS.length] }} />
                <span className="legend-label">{entry.tipo_publicacion}</span>
                <strong className="legend-value">{entry.total}</strong>
              </li>
            ))}
          </ul>
        </div>
      </article>

      <article className="card bar-card">
        <div className="card-heading">
          <h2>Evolución del número de publicaciones por año</h2>
        </div>
        <div className="chart-area">
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={years}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="anio" />
              <YAxis allowDecimals={false} />
              <Tooltip />
              <Bar dataKey="total" fill="#214f87" radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </article>
    </section>
  );
}
