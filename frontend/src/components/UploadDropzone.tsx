import { useState } from "react";
import { useDropzone } from "react-dropzone";

type UploadResult = {
  load_id: number;
  inserted_rows: number;
  issues: Array<{ sheet: string; row: number; column: string; message: string }>;
};

type UploadDropzoneProps = {
  onUploadComplete?: (result: UploadResult) => void;
};

export function UploadDropzone({ onUploadComplete }: UploadDropzoneProps) {
  const [status, setStatus] = useState<string>("Arrastra un Excel o haz clic para cargarlo");

  const onDrop = async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (!file) {
      return;
    }

    const body = new FormData();
    body.append("file", file);
    setStatus(`Subiendo ${file.name}...`);

    try {
      const response = await fetch("/api/uploads/excel", {
        method: "POST",
        body,
      });
      if (!response.ok) {
        throw new Error(await response.text());
      }
      const result = (await response.json()) as UploadResult;
      setStatus(`Carga completada. Insertados: ${result.inserted_rows}. Incidencias: ${result.issues.length}`);
      onUploadComplete?.(result);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Error subiendo el fichero");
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
    <section {...getRootProps()} className={isDragActive ? "dropzone active" : "dropzone"}>
      <input {...getInputProps()} />
      <strong>Subir plantilla Excel</strong>
      <p>Arrastra el fichero aqui o haz clic para seleccionarlo.</p>
      <small>{status}</small>
    </section>
  );
}
