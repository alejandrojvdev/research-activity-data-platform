import { useEffect, useState, type FormEvent } from "react";

import { fetchManualImportSchema, submitManualImport } from "../api/client";
import type { ManualImportSheet, UploadResult } from "./importTypes";
import { UploadResultDialog } from "./UploadResultDialog";

type ManualUploadFormProps = {
  onUploadComplete?: (result: UploadResult) => void;
  layout?: "panel" | "modal";
  showHeader?: boolean;
};

function blankValues(fields: ManualImportSheet["fields"]) {
  return fields.reduce<Record<string, string>>((acc, field) => {
    acc[field.column] = "";
    return acc;
  }, {});
}

export function ManualUploadForm({
  onUploadComplete,
  layout = "panel",
  showHeader = true,
}: ManualUploadFormProps) {
  // El formulario se genera desde metadata del backend para mantenerse alineado
  // con las hojas Excel soportadas por el ETL.
  const [sheets, setSheets] = useState<ManualImportSheet[]>([]);
  const [selectedSheetName, setSelectedSheetName] = useState("");
  const [formValues, setFormValues] = useState<Record<string, string>>({});
  const [loadingSchema, setLoadingSchema] = useState(true);
  const [schemaError, setSchemaError] = useState<string | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [phase, setPhase] = useState<"idle" | "uploading" | "done" | "error">("idle");
  const [result, setResult] = useState<UploadResult | null>(null);
  const [errorDetail, setErrorDetail] = useState<string | null>(null);

  useEffect(() => {
    let active = true;

    async function loadSchema() {
      setLoadingSchema(true);
      setSchemaError(null);
      try {
        const response = await fetchManualImportSchema();
        if (!active) {
          return;
        }
        setSheets(response.sheets);
        const firstSheet = response.sheets[0];
        if (firstSheet) {
          setSelectedSheetName(firstSheet.name);
          setFormValues(blankValues(firstSheet.fields));
        }
      } catch (error) {
        if (!active) {
          return;
        }
        const message = error instanceof Error ? error.message : "No se pudo cargar el formulario manual";
        setSchemaError(message);
      } finally {
        if (active) {
          setLoadingSchema(false);
        }
      }
    }

    void loadSchema();

    return () => {
      active = false;
    };
  }, []);

  const selectedSheet = sheets.find((sheet) => sheet.name === selectedSheetName) ?? null;

  const handleSheetChange = (sheetName: string) => {
    // Cambiar de hoja reinicia los valores al contrato de ese dominio.
    const nextSheet = sheets.find((sheet) => sheet.name === sheetName);
    setSelectedSheetName(sheetName);
    setFormValues(nextSheet ? blankValues(nextSheet.fields) : {});
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!selectedSheet) {
      return;
    }

    // El dialogo refleja el mismo resumen de incidencias que una carga Excel.
    setDialogOpen(true);
    setPhase("uploading");
    setResult(null);
    setErrorDetail(null);

    try {
      const uploadResult = await submitManualImport({
        sheet: selectedSheet.name,
        values: formValues,
      });
      setResult(uploadResult);
      setPhase("done");
      setFormValues(blankValues(selectedSheet.fields));
      onUploadComplete?.(uploadResult);
    } catch (error) {
      const message = error instanceof Error ? error.message : "No se pudo guardar el registro";
      setPhase("error");
      setErrorDetail(message);
    }
  };

  return (
    <>
      <section className={layout === "modal" ? "manual-import-panel manual-import-panel-modal" : "manual-import-panel"}>
        {showHeader ? (
          <div className="manual-import-header">
            <div>
              <strong>Alta manual por formulario</strong>
              <p>Selecciona la hoja del Excel que quieres completar y rellena solo los campos necesarios.</p>
            </div>
            {selectedSheet ? <span className="manual-sheet-tag">{selectedSheet.label}</span> : null}
          </div>
        ) : null}

        {loadingSchema ? <p className="inline-loading">Cargando configuracion del formulario...</p> : null}
        {schemaError ? <p className="inline-error">{schemaError}</p> : null}

        {!loadingSchema && !schemaError && selectedSheet ? (
          <form className="manual-import-form" onSubmit={handleSubmit}>
            <label className="manual-field full-span">
              <span className="manual-label">Tipo de dato</span>
              <select
                className="manual-input"
                value={selectedSheetName}
                onChange={(event) => handleSheetChange(event.target.value)}
              >
                {sheets.map((sheet) => (
                  <option key={sheet.name} value={sheet.name}>
                    {sheet.label}
                  </option>
                ))}
              </select>
              <small>{selectedSheet.description}</small>
            </label>

            {selectedSheet.fields.map((field) => {
              const fieldId = `manual-${selectedSheet.name}-${field.column}`;
              const isTextarea = field.input_type === "textarea";
              const hasOptions = (field.options?.length ?? 0) > 0;

              return (
                <label key={field.column} className={`manual-field ${isTextarea ? "full-span" : ""}`} htmlFor={fieldId}>
                  <span className="manual-label">
                    {field.label}
                    {field.required ? <em>Obligatorio</em> : null}
                  </span>
                  {hasOptions ? (
                    <select
                      id={fieldId}
                      className="manual-input"
                      value={formValues[field.column] ?? ""}
                      required={field.required}
                      onChange={(event) =>
                        setFormValues((current) => ({
                          ...current,
                          [field.column]: event.target.value,
                        }))
                      }
                    >
                      <option value="">{field.required ? "Selecciona una opcion" : "Sin especificar"}</option>
                      {field.options?.map((option) => (
                        <option key={option} value={option}>
                          {option}
                        </option>
                      ))}
                    </select>
                  ) : isTextarea ? (
                    <textarea
                      id={fieldId}
                      className="manual-input manual-textarea"
                      value={formValues[field.column] ?? ""}
                      required={field.required}
                      onChange={(event) =>
                        setFormValues((current) => ({
                          ...current,
                          [field.column]: event.target.value,
                        }))
                      }
                    />
                  ) : (
                    <input
                      id={fieldId}
                      className="manual-input"
                      type={field.input_type}
                      min={field.input_type === "number" ? (field.min_value ?? undefined) : undefined}
                      value={formValues[field.column] ?? ""}
                      required={field.required}
                      onChange={(event) =>
                        setFormValues((current) => ({
                          ...current,
                          [field.column]: event.target.value,
                        }))
                      }
                    />
                  )}
                  {field.help_text ? <small>{field.help_text}</small> : null}
                </label>
              );
            })}

            <div className="manual-actions full-span">
              <button className="secondary-button" type="submit">
                Guardar registro
              </button>
            </div>
          </form>
        ) : null}
      </section>

      <UploadResultDialog
        open={dialogOpen}
        title={selectedSheet ? `Entrada manual - ${selectedSheet.label}` : "Entrada manual"}
        eyebrow="Importacion manual"
        phase={phase}
        result={result}
        errorDetail={errorDetail}
        onClose={() => setDialogOpen(false)}
      />
    </>
  );
}
