import { useMemo } from "react";

import type { UploadIssue, UploadResult } from "./importTypes";

type UploadResultDialogProps = {
  open: boolean;
  title: string;
  eyebrow?: string;
  phase: "idle" | "uploading" | "done" | "error";
  result: UploadResult | null;
  errorDetail?: string | null;
  onClose: () => void;
};

function groupIssuesBySheet(issues: UploadIssue[]) {
  return issues.reduce<Record<string, UploadIssue[]>>((acc, issue) => {
    acc[issue.sheet] ??= [];
    acc[issue.sheet].push(issue);
    return acc;
  }, {});
}

export function UploadResultDialog({
  open,
  title,
  eyebrow = "Importacion de datos",
  phase,
  result,
  errorDetail,
  onClose,
}: UploadResultDialogProps) {
  // Agrupa incidencias por hoja para que el usuario vea rapidamente donde se
  // rechazo informacion durante la carga.
  const issuesBySheet = useMemo(() => groupIssuesBySheet(result?.issues ?? []), [result]);

  if (!open) {
    return null;
  }

  return (
    <div className="upload-dialog-backdrop" role="presentation" onClick={onClose}>
      <section
        className="upload-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="upload-dialog-title"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="upload-dialog-header">
          <div>
            <p className="eyebrow">{eyebrow}</p>
            <h2 id="upload-dialog-title">{title}</h2>
          </div>
          <button className="dialog-close" type="button" onClick={onClose}>
            Cerrar
          </button>
        </div>

        {phase === "uploading" ? (
          <div className="upload-state">
            <div className="upload-spinner" aria-hidden="true" />
            <div>
              <strong>Cargando datos...</strong>
            </div>
          </div>
        ) : null}

        {phase === "error" ? (
          <div className="upload-error-panel">
            <strong>No se pudo completar la importacion</strong>
            <p>{errorDetail}</p>
          </div>
        ) : null}

        {phase === "done" && result ? (
          <div className="upload-results">
            <div className="upload-results-summary">
              <strong>{result.inserted_rows}</strong>
              <span>registros insertados en core</span>
              <strong>{result.issues.length}</strong>
              <span>incidencias detectadas</span>
            </div>

            <section className="upload-sheet-grid">
              {result.sheet_summaries.map((sheet) => (
                <article key={sheet.sheet} className="upload-sheet-card">
                  <h3>{sheet.sheet}</h3>
                  <dl>
                    <div>
                      <dt>Filas origen</dt>
                      <dd>{sheet.source_rows}</dd>
                    </div>
                    <div>
                      <dt>Aceptadas</dt>
                      <dd>{sheet.accepted_rows}</dd>
                    </div>
                    <div>
                      <dt>Rechazadas</dt>
                      <dd>{sheet.rejected_rows}</dd>
                    </div>
                    <div>
                      <dt>Insertadas core</dt>
                      <dd>{sheet.inserted_rows}</dd>
                    </div>
                  </dl>
                  <p className={sheet.issue_count > 0 ? "sheet-warning-count warning" : "sheet-warning-count"}>
                    Incidencias: {sheet.issue_count}
                  </p>
                  {sheet.issue_count > 0 ? (
                    <div className="sheet-issues">
                      <h4>Filas no cargadas</h4>
                      <ul>
                        {(issuesBySheet[sheet.sheet] ?? []).map((issue, index) => (
                          <li key={`${sheet.sheet}-${issue.row}-${issue.column}-${index}`}>
                            <strong>Fila {issue.row}</strong>
                            <span>Columna: {issue.column}</span>
                            <p>{issue.message}</p>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ) : (
                    <p className="sheet-ok-state">Sin incidencias en esta hoja.</p>
                  )}
                </article>
              ))}
            </section>
          </div>
        ) : null}
      </section>
    </div>
  );
}
