import { useState } from "react";
import { useDropzone } from "react-dropzone";

import { submitExcelUpload } from "../api/client";
import type { UploadResult } from "./importTypes";
import { UploadResultDialog } from "./UploadResultDialog";

type UploadDropzoneProps = {
  onUploadComplete?: (result: UploadResult) => void;
};

export function UploadDropzone({ onUploadComplete }: UploadDropzoneProps) {
  // Encapsula el flujo de subida de fichero y el estado visible al usuario.
  const [dialogOpen, setDialogOpen] = useState(false);
  const [phase, setPhase] = useState<"idle" | "uploading" | "done" | "error">("idle");
  const [status, setStatus] = useState<string>("Arrastra un Excel o haz clic para cargarlo");
  const [result, setResult] = useState<UploadResult | null>(null);
  const [errorDetail, setErrorDetail] = useState<string | null>(null);
  const [fileName, setFileName] = useState<string>("");

  const onDrop = async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (!file) {
      return;
    }

    // Se envía el fichero original para que el backend pueda auditarlo y leerlo.
    const body = new FormData();
    body.append("file", file);

    setFileName(file.name);
    setDialogOpen(true);
    setPhase("uploading");
    setResult(null);
    setErrorDetail(null);
    setStatus(`Procesando ${file.name}...`);

    try {
      const uploadResult = await submitExcelUpload(body);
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
        <span className="dropzone-kicker">Excel</span>
        <strong>Subir plantilla Excel</strong>
        <p>Arrastra el fichero aquí o haz clic para seleccionarlo.</p>
        <small>{status}</small>
      </section>

      <UploadResultDialog
        open={dialogOpen}
        title={fileName || "Carga de Excel"}
        phase={phase}
        result={result}
        errorDetail={errorDetail}
        onClose={() => setDialogOpen(false)}
      />
    </>
  );
}
