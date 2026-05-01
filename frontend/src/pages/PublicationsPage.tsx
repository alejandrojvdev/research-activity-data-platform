import { useEffect, useState } from "react";

import { fetchPublicationsSummary, type PublicationsSummary } from "../api/client";
import { ChartHeading } from "../components/ChartHeading";
import { DataTable } from "../components/DataTable";
import { DonutChart } from "../components/DonutChart";
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
import { SimpleBarChart } from "../components/SimpleBarChart";
import { CHART_PRIMARY, CHART_SECONDARY, CHART_TERTIARY } from "../utils/chartTheme";
import { formatDecimal, formatPercent, latestYear, percentValue, yearSpanLabel } from "../utils/dashboardMetrics";
import { formatText } from "../utils/formatters";

type PublicationsPageProps = {
  refreshToken?: number;
};

export function PublicationsPage({ refreshToken = 0 }: PublicationsPageProps) {
  // Vista de publicaciones: combina KPIs, gráficos y detalle tabular.
  const [data, setData] = useState<PublicationsSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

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

  const rows = data?.rows ?? [];
  const metrics = data?.metrics;
  const publicationYearSeries = (data?.year_stats ?? []).map((entry) => ({
    ...entry,
    yearLabel: String(entry.year),
  }));
  const totalPublications = metrics?.total_publications ?? 0;
  const collaborativePublications = metrics?.collaborative_publications ?? 0;
  const doiPublications = rows.filter((row) => Boolean(row.doi?.trim())).length;
  const uniqueAuthors = metrics?.unique_authors ?? 0;
  const averagePublicationsByAuthor = uniqueAuthors ? totalPublications / uniqueAuthors : 0;
  const latestPublicationYear = latestYear(data?.year_stats ?? []);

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
          {
            label: "Publicaciones",
            value: totalPublications,
            detail: yearSpanLabel(data?.year_stats ?? []),
            icon: "book",
            tone: "blue",
          },
          {
            label: "Coautoría",
            value: formatPercent(collaborativePublications, totalPublications),
            detail: `${collaborativePublications} publicaciones colaborativas`,
            icon: "link",
            tone: "cyan",
            progress: percentValue(collaborativePublications, totalPublications),
          },
          {
            label: "Autores activos",
            value: uniqueAuthors,
            detail: `${formatDecimal(averagePublicationsByAuthor)} publicaciones por autor`,
            icon: "users",
            tone: "green",
          },
          {
            label: "Cobertura DOI",
            value: formatPercent(doiPublications, totalPublications),
            detail: `${doiPublications} registros con DOI`,
            icon: "shield",
            tone: "violet",
            progress: percentValue(doiPublications, totalPublications),
          },
          {
            label: "Tipologías",
            value: metrics?.publication_types,
            detail: "Diversidad documental",
            icon: "layers",
            tone: "amber",
          },
          {
            label: "Último año",
            value: latestPublicationYear ?? "-",
            detail: `${publicationYearSeries.length} años con producción`,
            icon: "calendar",
            tone: "slate",
          },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <ChartHeading
            title="Distribución por tipo"
            description="Resume la distribución de publicaciones por tipo documental."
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
            description="Muestra la evolución anual de las publicaciones registradas."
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
            description="Identifica a los autores con más publicaciones asociadas."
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
            description="Muestra las parejas de coautoría con más publicaciones compartidas."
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
        columns={[
          {
            key: "title",
            label: "Título",
            render: (row) => row.titulo_publicacion,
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
