// Tipos compartidos por el flujo de importación Excel y manual.
export type UploadIssue = {
  sheet: string;
  row: number;
  column: string;
  message: string;
};

export type UploadSheetSummary = {
  sheet: string;
  source_rows: number;
  accepted_rows: number;
  rejected_rows: number;
  inserted_rows: number;
  issue_count: number;
};

export type UploadResult = {
  load_id: number;
  filename: string;
  inserted_rows: number;
  sheet_summaries: UploadSheetSummary[];
  issues: UploadIssue[];
};

export type ManualImportField = {
  column: string;
  label: string;
  required: boolean;
  input_type: "text" | "number" | "date" | "textarea";
  help_text?: string | null;
  min_value?: number | null;
  options?: string[];
};

export type ManualImportSheet = {
  name: string;
  label: string;
  description: string;
  fields: ManualImportField[];
};
