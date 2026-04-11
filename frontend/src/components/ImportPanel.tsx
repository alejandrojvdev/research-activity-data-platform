import { useState } from "react";

import { ManualUploadForm } from "./ManualUploadForm";
import type { UploadResult } from "./importTypes";
import { UploadDropzone } from "./UploadDropzone";

type ImportPanelProps = {
  onUploadComplete?: (result: UploadResult) => void;
};

export function ImportPanel({ onUploadComplete }: ImportPanelProps) {
  const [manualModalOpen, setManualModalOpen] = useState(false);

  return (
    <>
      <section className="import-panel">
        <div className="import-panel-actions">
          <button className="import-manual-button" type="button" onClick={() => setManualModalOpen(true)}>
            Importar por formulario
          </button>
        </div>

        <UploadDropzone onUploadComplete={onUploadComplete} />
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
