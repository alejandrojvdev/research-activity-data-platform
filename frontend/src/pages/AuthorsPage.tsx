import { useEffect, useState } from "react";

import {
  discardIncompleteAuthorCandidate,
  fetchDuplicateAuthorCandidates,
  fetchPeopleSummary,
  keepIncompleteAuthorCandidate,
  mergeDuplicateAuthorCandidate,
  recomputeDuplicateAuthorCandidates,
  rejectDuplicateAuthorCandidate,
  type DuplicateAuthorCandidate,
  type PeopleSummary,
} from "../api/client";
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
  // Esta pestaña mezcla analítica de personas con mantenimiento de duplicados.
  const [data, setData] = useState<PeopleSummary | null>(null);
  const [duplicates, setDuplicates] = useState<DuplicateAuthorCandidate[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [reviewBusyId, setReviewBusyId] = useState<number | null>(null);

  async function loadDashboard(cancelledRef?: { cancelled: boolean }) {
    setLoading(true);
    try {
      // Se cargan en paralelo resumen y candidatos porque ambos se muestran juntos.
      const [summary, duplicateCandidates] = await Promise.all([
        fetchPeopleSummary(),
        fetchDuplicateAuthorCandidates(),
      ]);
      if (cancelledRef?.cancelled) {
        return;
      }
      setData(summary);
      setDuplicates(duplicateCandidates);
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

  async function handleMerge(candidateId: number, keepPersonId: number | null) {
    if (keepPersonId === null) {
      setError("No se puede fusionar este candidato porque una de las personas ya no existe.");
      return;
    }
    setReviewBusyId(candidateId);
    try {
      await mergeDuplicateAuthorCandidate(candidateId, keepPersonId);
      await loadDashboard();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo fusionar el duplicado");
    } finally {
      setReviewBusyId(null);
    }
  }

  async function handleReject(candidateId: number) {
    setReviewBusyId(candidateId);
    try {
      await rejectDuplicateAuthorCandidate(candidateId);
      await loadDashboard();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo descartar el duplicado");
    } finally {
      setReviewBusyId(null);
    }
  }

  async function handleKeepIncomplete(candidateId: number) {
    setReviewBusyId(candidateId);
    try {
      await keepIncompleteAuthorCandidate(candidateId);
      await loadDashboard();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo conservar el autor");
    } finally {
      setReviewBusyId(null);
    }
  }

  async function handleDiscardIncomplete(candidateId: number) {
    setReviewBusyId(candidateId);
    try {
      await discardIncompleteAuthorCandidate(candidateId);
      await loadDashboard();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo eliminar el autor");
    } finally {
      setReviewBusyId(null);
    }
  }

  async function handleRecomputeDuplicates() {
    // Recalcula candidatos y refresca la visión analítica de la pestaña.
    setLoading(true);
    try {
      const duplicateCandidates = await recomputeDuplicateAuthorCandidates();
      if (duplicateCandidates) {
        setDuplicates(duplicateCandidates);
      }
      const summary = await fetchPeopleSummary();
      setData(summary);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudieron recalcular los duplicados");
    } finally {
      setLoading(false);
    }
  }

  const highConfidence = duplicates.filter((row) => row.score >= 0.94).length;
  const incompleteIdentity = duplicates.filter((row) => row.id_personal_b === null).length;
  const peopleWithActivity = (data?.rows ?? []).filter((row) => row.total_contributions > 0).length;
  const totalPeople = data?.metrics.total_people ?? 0;
  const multiDomainPeople = data?.metrics.multi_domain_people ?? 0;
  const totalContributions = (data?.rows ?? []).reduce((acc, row) => acc + row.total_contributions, 0);
  const averageContributions = peopleWithActivity ? totalContributions / peopleWithActivity : 0;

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
            label: "Duplicados",
            value: duplicates.length,
            detail: `${highConfidence} de alta confianza`,
            icon: "shield",
            tone: duplicates.length > 0 ? "amber" : "green",
          },
          {
            label: "Identidad incompleta",
            value: incompleteIdentity,
            detail: "Registros que requieren revisión",
            icon: "database",
            tone: incompleteIdentity > 0 ? "red" : "slate",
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

      <section className="duplicate-manager">
        <div className="duplicate-manager-header">
          <div>
            <p className="eyebrow">Calidad del dato</p>
            <h2>Revisión de posibles duplicados</h2>
            <p className="page-note">
              Este bloque queda separado de los indicadores principales y sirve para mantenimiento del dato.
            </p>
          </div>
          <button className="secondary-button duplicate-manager-button" type="button" onClick={() => void handleRecomputeDuplicates()}>
            Recalcular candidatos
          </button>
        </div>

        <div className="duplicate-manager-metrics">
          <article className="duplicate-highlight-card">
            <span>Pendientes</span>
            <strong>{duplicates.length}</strong>
          </article>
          <article className="duplicate-highlight-card">
            <span>Alta confianza</span>
            <strong>{highConfidence}</strong>
          </article>
          <article className="duplicate-highlight-card">
            <span>Identidad incompleta</span>
            <strong>{incompleteIdentity}</strong>
          </article>
          <article className="duplicate-highlight-card">
            <span>Regla apellidos</span>
            <strong>{duplicates.filter((row) => row.reason.includes("apellido")).length}</strong>
          </article>
        </div>

        <DataTable
          title="Candidatos a duplicado"
          rows={duplicates}
          columns={[
            { key: "left", label: "Autor A", render: (row) => row.nombre_a },
            { key: "right", label: "Autor B", render: (row) => (row.id_personal_b === null ? "-" : row.nombre_b) },
            { key: "score", label: "Score", render: (row) => row.score.toFixed(2) },
            { key: "reason", label: "Motivo", render: (row) => row.reason },
            { key: "totalA", label: "Datos A", render: (row) => row.total_contributions_a },
            { key: "totalB", label: "Datos B", render: (row) => (row.id_personal_b === null ? "-" : row.total_contributions_b) },
            {
              key: "actions",
              label: "Acciones",
              render: (row) => (
                <div className="duplicate-actions">
                  {row.id_personal_b === null ? (
                    <>
                      <button
                        className="secondary-button"
                        type="button"
                        disabled={reviewBusyId === row.id}
                        onClick={() => void handleKeepIncomplete(row.id)}
                      >
                        Conservar
                      </button>
                      <button
                        className="danger-button"
                        type="button"
                        disabled={reviewBusyId === row.id}
                        onClick={() => void handleDiscardIncomplete(row.id)}
                      >
                        Eliminar
                      </button>
                    </>
                  ) : (
                    <button
                      className="secondary-button"
                      type="button"
                      disabled={reviewBusyId === row.id}
                      onClick={() => void handleMerge(row.id, row.id_personal_a)}
                    >
                      Conservar A
                    </button>
                  )}
                  {row.id_personal_b !== null ? (
                    <button
                      className="secondary-button"
                      type="button"
                      disabled={reviewBusyId === row.id}
                      onClick={() => void handleMerge(row.id, row.id_personal_b)}
                    >
                      Conservar B
                    </button>
                  ) : null}
                  {row.id_personal_b !== null ? (
                    <button
                      className="danger-button"
                      type="button"
                      disabled={reviewBusyId === row.id}
                      onClick={() => void handleReject(row.id)}
                    >
                      Descartar
                    </button>
                  ) : null}
                </div>
              ),
            },
          ]}
        />
      </section>
    </section>
  );
}
