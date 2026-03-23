import { useMemo, useState } from "react";
import { useDropzone } from "react-dropzone";

type UploadIssue = {
  sheet: string;
  row: number;
  column: string;
  message: string;
};

type UploadSheetSummary = {
  sheet: string;
  source_rows: number;
  accepted_rows: number;
  rejected_rows: number;
  inserted_rows: number;
  issue_count: number;
};

type UploadResult = {
  load_id: number;
  filename: string;
  inserted_rows: number;
  sheet_summaries: UploadSheetSummary[];
  issues: UploadIssue[];
};

type UploadDropzoneProps = {
  onUploadComplete?: (result: UploadResult) => void;
};

function groupIssuesBySheet(issues: UploadIssue[]) {
  return issues.reduce<Record<string, UploadIssue[]>>((acc, issue) => {
    acc[issue.sheet] ??= [];
    acc[issue.sheet].push(issue);
    return acc;
  }, {});
}

export function UploadDropzone({ onUploadComplete }: UploadDropzoneProps) {
  const [dialogOpen, setDialogOpen] = useState(false);
  const [phase, setPhase] = useState<"idle" | "uploading" | "done" | "error">("idle");
  const [status, setStatus] = useState<string>("Arrastra un Excel o haz clic para cargarlo");
  const [result, setResult] = useState<UploadResult | null>(null);
  const [errorDetail, setErrorDetail] = useState<string | null>(null);
  const [fileName, setFileName] = useState<string>("");

  const issuesBySheet = useMemo(() => groupIssuesBySheet(result?.issues ?? []), [result]);

  const onDrop = async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (!file) {
      return;
    }

    const body = new FormData();
    body.append("file", file);

    setFileName(file.name);
    setDialogOpen(true);
    setPhase("uploading");
    setResult(null);
    setErrorDetail(null);
    setStatus(`Procesando ${file.name}...`);

    try {
      const response = await fetch("/api/uploads/excel", {
        method: "POST",
        body,
      });
      if (!response.ok) {
        throw new Error(await response.text());
      }
      const uploadResult = (await response.json()) as UploadResult;
      setResult(uploadResult);
      setPhase("done");
      setStatus(
        `Carga completada. Insertados en core: ${uploadResult.inserted_rows}. Incidencias: ${uploadResult.issues.length}`,
      );
      onUploadComplete?.(uploadResult);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Error subiendo el fichero";
      setPhase("error");
      setErrorDetail(message);
      setStatus(message);
    }
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: {
      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
      "application/vnd.ms-excel": [".xls"],
    },
    maxFiles: 1,
    onDrop,
  });

  return (
    <>
      <section {...getRootProps()} className={isDragActive ? "dropzone active" : "dropzone"}>
        <input {...getInputProps()} />
        <strong>Subir plantilla Excel</strong>
        <p>Arrastra el fichero aquí o haz clic para seleccionarlo.</p>
        <small>{status}</small>
      </section>

      {dialogOpen ? (
        <div className="upload-dialog-backdrop" role="presentation" onClick={() => setDialogOpen(false)}>
          <section
            className="upload-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="upload-dialog-title"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="upload-dialog-header">
              <div>
                <p className="eyebrow">Importación de datos</p>
                <h2 id="upload-dialog-title">{fileName || "Carga de Excel"}</h2>
              </div>
              <button className="dialog-close" type="button" onClick={() => setDialogOpen(false)}>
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
                <strong>No se pudo completar la importación</strong>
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
      ) : null}
    </>
  );
}
