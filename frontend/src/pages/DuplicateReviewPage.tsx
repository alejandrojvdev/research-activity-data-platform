import { useEffect, useState } from "react";

import {
  discardIncompleteAuthorCandidate,
  fetchDuplicateAuthorCandidates,
  keepIncompleteAuthorCandidate,
  mergeDuplicateAuthorCandidate,
  recomputeDuplicateAuthorCandidates,
  rejectDuplicateAuthorCandidate,
  type DuplicateAuthorCandidate,
} from "../api/client";
import { DataTable } from "../components/DataTable";
import { MetricCards } from "../components/MetricCards";

type DuplicateReviewPageProps = {
  refreshToken?: number;
  onCandidatesChange?: (duplicates: DuplicateAuthorCandidate[]) => void;
};

export function DuplicateReviewPage({ refreshToken = 0, onCandidatesChange }: DuplicateReviewPageProps) {
  // Pantalla alternativa centrada solo en la revisión manual de duplicados.
  const [duplicates, setDuplicates] = useState<DuplicateAuthorCandidate[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [reviewBusyId, setReviewBusyId] = useState<number | null>(null);

  async function loadDuplicates(cancelledRef?: { cancelled: boolean }) {
    setLoading(true);
    try {
      const duplicateCandidates = await fetchDuplicateAuthorCandidates();
      if (cancelledRef?.cancelled) {
        return;
      }
      setDuplicates(duplicateCandidates);
      onCandidatesChange?.(duplicateCandidates);
      setError(null);
    } catch (err) {
      if (!cancelledRef?.cancelled) {
        setError(err instanceof Error ? err.message : "No se pudo cargar la revisión de duplicados");
      }
    } finally {
      if (!cancelledRef?.cancelled) {
        setLoading(false);
      }
    }
  }

  useEffect(() => {
    const cancelledRef = { cancelled: false };
    void loadDuplicates(cancelledRef);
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
      await loadDuplicates();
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
      await loadDuplicates();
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
      await loadDuplicates();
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
      await loadDuplicates();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo eliminar el autor");
    } finally {
      setReviewBusyId(null);
    }
  }

  async function handleRecomputeDuplicates() {
    // Fuerza el recálculo de candidatos sin necesidad de relanzar una carga ETL.
    setLoading(true);
    try {
      const duplicateCandidates = await recomputeDuplicateAuthorCandidates();
      setDuplicates(duplicateCandidates);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudieron recalcular los duplicados");
    } finally {
      setLoading(false);
    }
  }

  const highConfidence = duplicates.filter((row) => row.score >= 0.94).length;
  const incompleteIdentity = duplicates.filter((row) => row.id_personal_b === null).length;

  return (
    <section className="dashboard-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Duplicados</p>
          <h2>Revisión manual y fusión de autores candidatos</h2>
        </div>
        {loading ? <p className="inline-loading">Cargando duplicados...</p> : null}
        {error ? <p className="inline-error">{error}</p> : null}
      </div>

      <MetricCards
        items={[
          { label: "Pendientes", value: duplicates.length },
          { label: "Alta confianza", value: highConfidence },
          { label: "Identidad incompleta", value: incompleteIdentity },
          { label: "Regla apellidos", value: duplicates.filter((row) => row.reason.includes("apellido")).length },
        ]}
      />

      <article className="card full-span">
        <p className="page-note">
          Al conservar uno de los dos registros se fusionan sus relaciones en publicaciones, proyectos, informes,
          propiedad y premios. El autor descartado desaparece como entidad independiente y sus alias se conservan.
        </p>
      </article>

      <DataTable
        title="Candidatos a duplicado"
        rows={duplicates}
        actions={
          <button className="secondary-button" type="button" onClick={() => void handleRecomputeDuplicates()}>
            Recalcular candidatos
          </button>
        }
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
  );
}
