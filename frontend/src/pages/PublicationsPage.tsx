import { useEffect, useState } from "react";

import {
  deletePublication,
  fetchPublicationsSummary,
  type Publication,
  type PublicationsSummary,
} from "../api/client";
import { ChartHeading } from "../components/ChartHeading";
import { DataTable } from "../components/DataTable";
import { DonutChart } from "../components/DonutChart";
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
import { SimpleBarChart } from "../components/SimpleBarChart";
import { CHART_PRIMARY, CHART_SECONDARY, CHART_TERTIARY } from "../utils/chartTheme";
import { formatText } from "../utils/formatters";

type PublicationsPageProps = {
  refreshToken?: number;
};

export function PublicationsPage({ refreshToken = 0 }: PublicationsPageProps) {
  // Vista de publicaciones: combina KPIs, gráficos y detalle eliminable.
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
    // La página fuerza recarga tras borrar para mantener métricas y tabla coherentes.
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
          <h2>Producción científica, tipología y colaboración</h2>
        </div>
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          { label: "Publicaciones", value: metrics?.total_publications },
          { label: "Tipos", value: metrics?.publication_types },
          { label: "Autores implicados", value: metrics?.unique_authors },
          { label: "Con coautoría", value: metrics?.collaborative_publications },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <ChartHeading
            title="Distribución por tipo"
            description="Muestra el peso de cada tipo de publicación dentro del total registrado. La leyenda permite comparar rápidamente categorías y volúmenes."
          />
          <DonutChart
            data={data?.type_stats ?? []}
            nameKey="tipo_publicacion"
            valueKey="total"
            seriesName="Publicaciones"
          />
        </article>

        <article className="card chart-card">
          <ChartHeading
            title="Publicaciones por año"
            description="Representa la evolución anual de publicaciones registradas. El eje horizontal indica el año y el eje vertical el número de publicaciones."
          />
          <SimpleBarChart
            data={publicationYearSeries}
            xKey="yearLabel"
            yKey="total"
            color={CHART_PRIMARY}
            seriesName="Publicaciones"
            xAxisLabel="Año"
            yAxisLabel="N.º de publicaciones"
          />
        </article>

        <article className="card chart-card">
          <ChartHeading
            title="Autores más frecuentes"
            description="Ordena los autores con más publicaciones asociadas. El eje horizontal muestra el total y el eje vertical identifica a cada autor."
          />
          <HorizontalBarChart
            data={data?.author_stats ?? []}
            labelKey="nombre"
            valueKey="total"
            color={CHART_SECONDARY}
            seriesName="Publicaciones"
            xAxisLabel="N.º de publicaciones"
            yAxisLabel="Autor"
            labelWidth={220}
            rowHeight={38}
          />
        </article>

        <article className="card chart-card">
          <ChartHeading
            title="Coautorías más frecuentes"
            description="Lista las parejas de coautoría con mayor número de publicaciones compartidas. Permite detectar colaboraciones recurrentes dentro del conjunto de datos."
          />
          <HorizontalBarChart
            data={data?.collaboration_stats ?? []}
            labelKey="pair"
            valueKey="total"
            color={CHART_TERTIARY}
            seriesName="Publicaciones compartidas"
            xAxisLabel="N.º de publicaciones"
            yAxisLabel="Pareja de autores"
            labelWidth={320}
            rowHeight={40}
          />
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
