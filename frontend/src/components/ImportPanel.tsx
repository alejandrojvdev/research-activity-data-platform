import { useState } from "react";

import { ManualUploadForm } from "./ManualUploadForm";
import type { UploadResult } from "./importTypes";
import { UploadDropzone } from "./UploadDropzone";

type ImportPanelProps = {
  onUploadComplete?: (result: UploadResult) => void;
};

export function ImportPanel({ onUploadComplete }: ImportPanelProps) {
  // Punto de entrada unico para los dos modos de ingestion del sistema.
  const [manualModalOpen, setManualModalOpen] = useState(false);

  return (
    <>
      <section className="import-panel">
        <div className="import-panel-intro">
          <div>
            <p className="eyebrow">Carga de datos</p>
            <h3>Elige el modo de importacion</h3>
          </div>
        </div>

        <div className="import-option-grid">
          <article className="import-option-card">
            <div className="import-option-copy">
              <p className="import-option-kicker">Formulario manual</p>
              <h4>Introducir un registro</h4>
            </div>

            <button className="secondary-button import-manual-button" type="button" onClick={() => setManualModalOpen(true)}>
              Abrir formulario manual
            </button>
          </article>

          <article className="import-option-card import-option-card-emphasis">
            <div className="import-option-copy">
              <p className="import-option-kicker">Plantilla Excel</p>
              <h4>Importar desde fichero</h4>
            </div>

            <UploadDropzone onUploadComplete={onUploadComplete} />
          </article>
        </div>
      </section>

      {manualModalOpen ? (
        <div className="upload-dialog-backdrop" role="presentation" onClick={() => setManualModalOpen(false)}>
          <section
            className="upload-dialog manual-entry-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="manual-entry-title"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="upload-dialog-header">
              <div>
                <p className="eyebrow">Importacion manual</p>
                <h2 id="manual-entry-title">Introducir datos por formulario</h2>
              </div>
              <button className="dialog-close" type="button" onClick={() => setManualModalOpen(false)}>
                Cerrar
              </button>
            </div>

            <p className="manual-entry-note">
              Selecciona el tipo de dato segun la hoja del Excel y completa solo los campos que necesites.
            </p>

            <ManualUploadForm onUploadComplete={onUploadComplete} layout="modal" showHeader={false} />
          </section>
        </div>
      ) : null}
    </>
  );
}
