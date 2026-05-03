import { useEffect, useState } from "react";

import { fetchPeopleSummary, type PeopleSummary } from "../api/client";
import { ChartHeading } from "../components/ChartHeading";
import { DataTable } from "../components/DataTable";
import { MetricCards } from "../components/MetricCards";
import { SimpleBarChart } from "../components/SimpleBarChart";
import { CHART_PRIMARY, CHART_TERTIARY } from "../utils/chartTheme";
import { formatDecimal, formatPercent, percentValue } from "../utils/dashboardMetrics";

type AuthorsPageProps = {
  refreshToken?: number;
};

export function AuthorsPage({ refreshToken = 0 }: AuthorsPageProps) {
  // Vista analítica de personas; las operaciones de mantenimiento viven en admin.
  const [data, setData] = useState<PeopleSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  async function loadDashboard(cancelledRef?: { cancelled: boolean }) {
    setLoading(true);
    try {
      const summary = await fetchPeopleSummary();
      if (cancelledRef?.cancelled) {
        return;
      }
      setData(summary);
      setError(null);
    } catch (err) {
      if (!cancelledRef?.cancelled) {
        setError(err instanceof Error ? err.message : "No se pudo cargar la pestaña de autores");
      }
    } finally {
      if (!cancelledRef?.cancelled) {
        setLoading(false);
      }
    }
  }

  useEffect(() => {
    const cancelledRef = { cancelled: false };
    void loadDashboard(cancelledRef);
    return () => {
      cancelledRef.cancelled = true;
    };
  }, [refreshToken]);

  const peopleWithActivity = (data?.rows ?? []).filter((row) => row.total_contributions > 0).length;
  const totalPeople = data?.metrics.total_people ?? 0;
  const multiDomainPeople = data?.metrics.multi_domain_people ?? 0;
  const totalContributions = (data?.rows ?? []).reduce((acc, row) => acc + row.total_contributions, 0);
  const averageContributions = peopleWithActivity ? totalContributions / peopleWithActivity : 0;
  const peopleWithPublications = data?.metrics.with_publications ?? 0;
  const peopleWithProjects = data?.metrics.with_projects ?? 0;

  return (
    <section className="dashboard-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Autores</p>
          <h2>Personas investigadoras y presencia por dominio</h2>
        </div>
        {loading ? <p className="inline-loading">Cargando autores...</p> : null}
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          {
            label: "Personas",
            value: totalPeople,
            detail: "Catálogo investigador consolidado",
            icon: "users",
            tone: "blue",
          },
          {
            label: "Con actividad",
            value: formatPercent(peopleWithActivity, totalPeople),
            detail: `${peopleWithActivity} personas con contribuciones`,
            icon: "activity",
            tone: "green",
            progress: percentValue(peopleWithActivity, totalPeople),
          },
          {
            label: "Multidominio",
            value: formatPercent(multiDomainPeople, Math.max(peopleWithActivity, 1)),
            detail: `${multiDomainPeople} perfiles transversales`,
            icon: "layers",
            tone: "cyan",
            progress: percentValue(multiDomainPeople, Math.max(peopleWithActivity, 1)),
          },
          {
            label: "Contribuciones",
            value: totalContributions,
            detail: `${formatDecimal(averageContributions)} por persona activa`,
            icon: "chart",
            tone: "violet",
          },
          {
            label: "Publicaciones",
            value: formatPercent(peopleWithPublications, totalPeople),
            detail: `${peopleWithPublications} personas con publicaciones`,
            icon: "book",
            tone: "amber",
            progress: percentValue(peopleWithPublications, totalPeople),
          },
          {
            label: "Proyectos",
            value: formatPercent(peopleWithProjects, totalPeople),
            detail: `${peopleWithProjects} personas en proyectos`,
            icon: "database",
            tone: "slate",
            progress: percentValue(peopleWithProjects, totalPeople),
          },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <ChartHeading
            title="Presencia por dominio"
            description="Compara la presencia de personas investigadoras en cada dominio del conjunto de datos."
          />
          <SimpleBarChart
            data={data?.domain_presence ?? []}
            xKey="domain"
            yKey="people"
            color={CHART_PRIMARY}
            seriesName="Personas"
            xAxisLabel="Dominio"
            yAxisLabel="N.º de personas"
            xAxisHeight={78}
            xTickAngle={-15}
            xTickTextAnchor="end"
          />
        </article>

        <article className="card chart-card">
          <ChartHeading
            title="Cruce entre dominios"
            description="Muestra cuántos dominios distintos concentran la actividad de las personas investigadoras."
          />
          <SimpleBarChart
            data={data?.domain_mix ?? []}
            xKey="active_domains"
            yKey="total_people"
            color={CHART_TERTIARY}
            seriesName="Personas"
            xAxisLabel="Dominios activos"
            yAxisLabel="N.º de personas"
          />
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
          { key: "theses", label: "TFEs dirigidos", render: (row) => row.theses },
          { key: "total", label: "Total", render: (row) => row.total_contributions },
        ]}
      />
    </section>
  );
}
