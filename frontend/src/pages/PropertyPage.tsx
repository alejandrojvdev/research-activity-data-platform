import { useEffect, useState } from "react";

import { fetchPropertySummary, type PropertySummary } from "../api/client";
import { ChartHeading } from "../components/ChartHeading";
import { DataTable } from "../components/DataTable";
import { DonutChart } from "../components/DonutChart";
import { MetricCards } from "../components/MetricCards";
import { SimpleBarChart } from "../components/SimpleBarChart";
import { CHART_PRIMARY, CHART_TERTIARY } from "../utils/chartTheme";
import { formatPercent, latestYear, percentValue } from "../utils/dashboardMetrics";
import { formatDate, formatText, truncate } from "../utils/formatters";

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
          setError(err instanceof Error ? err.message : "No se pudo cargar la pestaña de propiedad intelectual");
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const totalRecords = data?.metrics.total_records ?? 0;
  const trademarkRecords = data?.trademark_rows.length ?? data?.metrics.trademarks ?? 0;
  const registrationCoverage = data?.metrics.with_registration_number ?? 0;
  const researcherLinks = (data?.patent_rows ?? []).reduce((acc, row) => acc + row.researchers, 0);
  const latestGrantYear = latestYear(data?.year_stats ?? []);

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
          {
            label: "Activos",
            value: totalRecords,
            detail: "Propiedad industrial y software",
            icon: "shield",
            tone: "blue",
          },
          {
            label: "Patentes/software",
            value: data?.metrics.patents_and_software,
            detail: formatPercent(data?.metrics.patents_and_software ?? 0, totalRecords),
            icon: "database",
            tone: "cyan",
            progress: percentValue(data?.metrics.patents_and_software ?? 0, totalRecords),
          },
          {
            label: "Marcas",
            value: trademarkRecords,
            detail: "Registros específicos de marca",
            icon: "award",
            tone: "violet",
          },
          {
            label: "Países",
            value: data?.metrics.countries,
            detail: "Alcance territorial",
            icon: "globe",
            tone: "green",
          },
          {
            label: "Con registro",
            value: formatPercent(registrationCoverage, totalRecords),
            detail: `${registrationCoverage} con número de registro`,
            icon: "percent",
            tone: "amber",
            progress: percentValue(registrationCoverage, totalRecords),
          },
          {
            label: "Participación",
            value: researcherLinks,
            detail: `Última concesión: ${latestGrantYear ?? "-"}`,
            icon: "users",
            tone: "slate",
          },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <ChartHeading
            title="Distribución por tipo"
            description="Resume la composición de los activos de propiedad intelectual por tipo registrado."
          />
          <DonutChart data={data?.type_stats ?? []} nameKey="tipo" valueKey="total" seriesName="Registros" />
        </article>

        <article className="card chart-card">
          <ChartHeading
            title="Concesiones por año"
            description="Muestra la evolución anual de las concesiones registradas."
          />
          <SimpleBarChart
            data={data?.year_stats ?? []}
            xKey="year"
            yKey="total"
            color={CHART_PRIMARY}
            seriesName="Concesiones"
            xAxisLabel="Año"
            yAxisLabel="N.º de concesiones"
          />
        </article>

        <article className="card chart-card full-span">
          <ChartHeading
            title="País de registro"
            description="Compara la distribución de activos registrados por país."
          />
          <SimpleBarChart
            data={data?.country_stats ?? []}
            xKey="pais"
            yKey="total"
            color={CHART_TERTIARY}
            seriesName="Registros"
            xAxisLabel="País"
            yAxisLabel="N.º de registros"
            height={320}
          />
        </article>
      </div>

      <DataTable
        title="Patentes y registros de software"
        rows={data?.patent_rows ?? []}
        columns={[
          { key: "name", label: "Nombre", render: (row) => row.nombre },
          { key: "type", label: "Tipo", render: (row) => row.tipo },
          { key: "country", label: "País", render: (row) => formatText(row.pais) },
          { key: "grant", label: "Concesión", render: (row) => formatDate(row.fecha_concesion) },
          { key: "application_date", label: "Solicitud", render: (row) => formatDate(row.fecha_solicitud) },
          { key: "registry", label: "Registro", render: (row) => formatText(row.num_registro) },
          { key: "request", label: "N.º solicitud", render: (row) => formatText(row.num_solicitud) },
          { key: "holders", label: "Titulares", render: (row) => truncate(row.entidades_titulares, 90) },
          { key: "companies", label: "Empresas", render: (row) => truncate(row.empresas_explotadoras, 90) },
          { key: "desc", label: "Descripción", render: (row) => truncate(row.descripcion, 110) },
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
