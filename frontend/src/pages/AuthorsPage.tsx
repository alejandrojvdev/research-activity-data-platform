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

import {
  fetchDuplicateAuthorCandidates,
  fetchPeopleSummary,
  discardIncompleteAuthorCandidate,
  keepIncompleteAuthorCandidate,
  mergeDuplicateAuthorCandidate,
  recomputeDuplicateAuthorCandidates,
  rejectDuplicateAuthorCandidate,
  type DuplicateAuthorCandidate,
  type PeopleSummary,
} from "../api/client";
import { DataTable } from "../components/DataTable";
import { MetricCards } from "../components/MetricCards";
import { CHART_PRIMARY, CHART_TERTIARY } from "../utils/chartTheme";

type AuthorsPageProps = {
  refreshToken?: number;
};

export function AuthorsPage({ refreshToken = 0 }: AuthorsPageProps) {
  // Esta pestana mezcla analitica de personas con mantenimiento de duplicados.
  const [data, setData] = useState<PeopleSummary | null>(null);
  const [duplicates, setDuplicates] = useState<DuplicateAuthorCandidate[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [reviewBusyId, setReviewBusyId] = useState<number | null>(null);

  async function loadDashboard(cancelledRef?: { cancelled: boolean }) {
    setLoading(true);
    try {
      // Se cargan en paralelo summary y candidatos porque ambos se muestran juntos.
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
        setError(err instanceof Error ? err.message : "No se pudo cargar la pestana de autores");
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
    // Recalcula candidatos y refresca la vision analitica de la pestana.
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
          { label: "Personas totales", value: data?.metrics.total_people },
          { label: "Con actividad", value: peopleWithActivity },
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
                <Bar dataKey="people" fill={CHART_PRIMARY} radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="card chart-card">
          <div className="card-heading">
            <h2>Cruce entre dominios</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data?.domain_mix ?? []}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="active_domains" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total_people" fill={CHART_TERTIARY} radius={[8, 8, 0, 0]} />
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
          { key: "theses", label: "TFEs dirigidos", render: (row) => row.theses },
          { key: "total", label: "Total", render: (row) => row.total_contributions },
        ]}
      />

      <section className="duplicate-manager">
        <div className="duplicate-manager-header">
          <div>
            <p className="eyebrow">Calidad del dato</p>
            <h2>Revision de posibles duplicados</h2>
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
