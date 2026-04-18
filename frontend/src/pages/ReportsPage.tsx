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

import { fetchReportsSummary, type ReportsSummary } from "../api/client";
import { DataTable } from "../components/DataTable";
import { HorizontalBarChart } from "../components/HorizontalBarChart";
import { MetricCards } from "../components/MetricCards";
import { CHART_PRIMARY, CHART_SECONDARY } from "../utils/chartTheme";
import { truncate } from "../utils/formatters";

export function ReportsPage() {
  // Vista de informes orientada a evolucion temporal y autoria.
  const [data, setData] = useState<ReportsSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const summary = await fetchReportsSummary();
        if (!cancelled) {
          setData(summary);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudo cargar la pestana de informes");
        }
      }
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const collaborativeReports = (data?.rows ?? []).filter((row) => row.author_count > 1).length;
  // Esta metrica se deriva en frontend porque ya llega el detalle de autores por informe.

  return (
    <section className="dashboard-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Informes</p>
          <h2>Produccion documental, evolucion y autoria</h2>
        </div>
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          { label: "Informes", value: data?.metrics.total_reports },
          { label: "Autores unicos", value: data?.metrics.unique_authors },
          { label: "Con coautoria", value: collaborativeReports },
        ]}
      />

      <div className="dashboard-grid">
        <article className="card chart-card">
          <div className="card-heading">
            <h2>Informes por ano</h2>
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

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Autores mas recurrentes</h2>
          </div>
          <HorizontalBarChart data={data?.author_stats ?? []} labelKey="nombre" valueKey="total" color={CHART_SECONDARY} />
        </article>
      </div>

      <DataTable
        title="Detalle de informes"
        rows={data?.rows ?? []}
        columns={[
          { key: "title", label: "Titulo", render: (row) => row.titulo_informe },
          { key: "year", label: "Ano", render: (row) => row.anio ?? "-" },
          { key: "authors", label: "Autores", render: (row) => row.autores || "-" },
          { key: "count", label: "N autores", render: (row) => row.author_count },
          { key: "desc", label: "Descripcion", render: (row) => truncate(row.descripcion, 140) },
        ]}
      />
    </section>
  );
}
