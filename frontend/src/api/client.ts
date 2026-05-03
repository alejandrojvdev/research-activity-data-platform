import type { ManualImportSheet, UploadResult } from "../components/importTypes";

const AUTH_TOKEN_STORAGE_KEY = "hulat-auth-token";

export type AuthRole = "admin" | "investigador";

export type AuthUser = {
  id: number;
  email: string;
  full_name: string | null;
  role: AuthRole;
  is_active: boolean;
  created_at?: string | null;
  updated_at?: string | null;
};

export type AuthTokenResponse = {
  access_token: string;
  token_type: "bearer";
  user: AuthUser;
};

export type LoginPayload = {
  email: string;
  password: string;
};

export type RegisterPayload = LoginPayload & {
  full_name?: string;
};

export function getStoredAuthToken(): string | null {
  if (typeof window === "undefined") {
    return null;
  }
  return window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY);
}

export function setStoredAuthToken(token: string | null): void {
  if (typeof window === "undefined") {
    return;
  }

  // Para este TFG se usa localStorage por sencillez. En produccion convendria
  // evolucionar a cookies httpOnly u otra estrategia con menor exposicion XSS.
  if (token) {
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
  }
}

function withAuthHeaders(init?: RequestInit): RequestInit | undefined {
  const token = getStoredAuthToken();
  if (!token) {
    return init;
  }

  const headers = new Headers(init?.headers);
  headers.set("Authorization", `Bearer ${token}`);
  return { ...init, headers };
}

function apiFetch(path: string, init?: RequestInit): Promise<Response> {
  const authInit = withAuthHeaders(init);
  return authInit ? fetch(path, authInit) : fetch(path);
}

async function readErrorMessage(response: Response, fallback: string): Promise<string> {
  const text = await response.text();
  if (!text) {
    return fallback;
  }
  try {
    const payload = JSON.parse(text) as { detail?: unknown };
    if (typeof payload.detail === "string") {
      return payload.detail;
    }
  } catch {
    return text;
  }
  return fallback;
}

// Este archivo concentra los contratos TypeScript y las llamadas fetch que
// comparten todas las páginas y componentes del frontend.
export type NamedCount = {
  total: number;
};

export type YearCount = {
  year: number;
  total: number;
};

export type MetricValue = string | number | null;

export type Publication = {
  id: number;
  titulo_publicacion: string;
  tipo_publicacion: string;
  anio: number | null;
  editorial: string | null;
  doi: string | null;
  autores: string;
};

export type PublicationsSummary = {
  metrics: {
    total_publications: number;
    publication_types: number;
    unique_authors: number;
    collaborative_publications: number;
  };
  type_stats: Array<{ tipo_publicacion: string; total: number }>;
  year_stats: YearCount[];
  author_stats: Array<{ nombre: string; total: number }>;
  collaboration_stats: Array<{ pair: string; total: number }>;
  rows: Publication[];
};

export type PersonRow = {
  id: number;
  nombre: string;
  publications: number;
  projects: number;
  reports: number;
  properties: number;
  awards: number;
  theses: number;
  total_contributions: number;
};

export type PeopleSummary = {
  metrics: {
    total_people: number;
    with_publications: number;
    with_projects: number;
    with_reports: number;
    with_properties: number;
    with_awards: number;
    with_theses: number;
    multi_domain_people: number;
  };
  domain_presence: Array<{ domain: string; people: number }>;
  domain_mix: Array<{ active_domains: number; total_people: number }>;
  rows: PersonRow[];
};

export type DuplicateAuthorCandidate = {
  id: number;
  id_personal_a: number | null;
  id_personal_b: number | null;
  nombre_a: string;
  nombre_b: string;
  score: number;
  reason: string;
  status: string;
  total_contributions_a: number;
  total_contributions_b: number;
};

export type ProjectRow = {
  codigo: string;
  titulo_proyecto: string;
  entidad_financiadora: string | null;
  fecha_inicio: string;
  fecha_fin: string | null;
  financiacion: string | null;
  comentarios: string | null;
  researchers: number;
};

export type ProjectsSummary = {
  metrics: {
    total_projects: number;
    active_projects: number;
    funders: number;
    first_start: string | null;
    last_end: string | null;
  };
  start_years: YearCount[];
  funders: Array<{ entidad_financiadora: string | null; total: number }>;
  rows: ProjectRow[];
};

export type PropertyRow = {
  id: number;
  tipo: string;
  nombre: string;
  fecha_concesion: string | null;
  fecha_solicitud: string | null;
  pais: string | null;
  num_registro: string | null;
  num_solicitud: string | null;
  entidades_titulares: string | null;
  empresas_explotadoras: string | null;
  descripcion: string | null;
  researchers: number;
};

export type TrademarkRow = {
  id: number;
  fecha: string | null;
  tipo: string | null;
  nombre: string;
  marca_nacional: string | null;
};

export type PropertySummary = {
  metrics: {
    total_records: number;
    trademarks: number;
    patents_and_software: number;
    with_registration_number: number;
    with_application_number: number;
    countries: number;
  };
  type_stats: Array<{ tipo: string; total: number }>;
  year_stats: YearCount[];
  country_stats: Array<{ pais: string; total: number }>;
  patent_rows: PropertyRow[];
  trademark_rows: TrademarkRow[];
};

export type ReportRow = {
  id: number;
  titulo_informe: string;
  anio: number | null;
  descripcion: string | null;
  autores: string;
  author_count: number;
};

export type ReportsSummary = {
  metrics: {
    total_reports: number;
    active_years: number;
    first_year: number | null;
    latest_year: number | null;
    unique_authors: number;
  };
  year_stats: YearCount[];
  author_stats: Array<{ nombre: string; total: number }>;
  rows: ReportRow[];
};

export type OutreachRow = {
  id: number;
  titulo_actividad: string;
  fecha_celebracion: string;
  tipo_actividad: string;
  tipo_impacto: string | null;
  ambito_geografico: string | null;
  entidad_organizadora: string | null;
  observaciones: string | null;
};

export type TrainingRow = {
  id: number;
  titulo: string;
  fecha_inicio: string | null;
  fecha_fin: string | null;
  horas: string | null;
  tipo_formacion: string;
  entidad_acogedora: string | null;
  ubicacion: string | null;
};

export type EngagementSummary = {
  metrics: {
    outreach_total: number;
    training_total: number;
    total_activities: number;
    outreach_organizers: number;
    training_hosts: number;
  };
  outreach_years: YearCount[];
  outreach_types: Array<{ tipo_actividad: string; total: number }>;
  outreach_impacts: Array<{ tipo_impacto: string | null; total: number }>;
  outreach_scopes: Array<{ ambito_geografico: string | null; total: number }>;
  training_types: Array<{ tipo_formacion: string; total: number }>;
  training_locations: Array<{ ubicacion: string | null; total: number }>;
  outreach_rows: OutreachRow[];
  training_rows: TrainingRow[];
};

export type AwardRow = {
  id: number;
  titulo: string;
  anio: number | null;
  tipo_premio: string;
  convocatoria: string | null;
  categoria: string | null;
  personal: string;
};

export type AwardsSummary = {
  metrics: {
    total_awards: number;
    received_awards: number;
    granted_awards: number;
    first_year: number | null;
    latest_year: number | null;
    people_recognized: number;
  };
  year_stats: YearCount[];
  type_stats: Array<{ tipo_premio: string; total: number }>;
  people_stats: Array<{ nombre: string; total: number }>;
  rows: AwardRow[];
};

export type ThesisRow = {
  id: number;
  titulo: string;
  tipo_proyecto: string;
  autor: string;
  fecha_publicacion: string | null;
  fecha_defensa: string | null;
  director: string | null;
  tutor: string | null;
  descripcion: string | null;
};

export type ThesesSummary = {
  metrics: {
    total_theses: number;
    thesis_types: number;
    directors: number;
  };
  type_stats: Array<{ tipo_proyecto: string; total: number }>;
  defense_years: YearCount[];
  director_stats: Array<{ director: string | null; total: number }>;
  rows: ThesisRow[];
};

export type ManualImportSchemaResponse = {
  sheets: ManualImportSheet[];
};

export type AssistantMessage = {
  role: "user" | "assistant";
  content: string;
};

export type AssistantSource = {
  source_type: "table_row" | "schema_doc" | "summary";
  table: string;
  record_id: string | null;
  label: string;
  snippet: string;
};

export type AssistantChatResponse = {
  answer: string;
  mode: "sql" | "rag" | "hybrid";
  sql_used: string | null;
  sources: AssistantSource[];
  warnings: string[];
  suggested_followups: string[];
};

export type AssistantStatusResponse = {
  ready: boolean;
  openai_configured: boolean;
  chat_model: string;
  embedding_model: string;
  index_path: string;
  collection_name: string;
  document_count: number;
  last_indexed_at: string | null;
  auto_reindex_on_upload: boolean;
  indexed_tables: string[];
};

async function getJson<T>(path: string): Promise<T> {
  // Wrapper minimo para homogeneizar manejo de errores en GET sencillos.
  const response = await apiFetch(path);
  if (!response.ok) {
    throw new Error(`Fallo al cargar ${path}`);
  }
  return response.json() as Promise<T>;
}

export async function registerUser(payload: RegisterPayload): Promise<AuthUser> {
  const response = await fetch("/auth/register", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await readErrorMessage(response, "No se pudo registrar el usuario"));
  }
  return response.json() as Promise<AuthUser>;
}

export async function loginUser(payload: LoginPayload): Promise<AuthTokenResponse> {
  const response = await fetch("/auth/login", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await readErrorMessage(response, "No se pudo iniciar sesion"));
  }
  return response.json() as Promise<AuthTokenResponse>;
}

export function fetchCurrentUser(): Promise<AuthUser> {
  return getJson<AuthUser>("/auth/me");
}

export function fetchPublicationsSummary() {
  return getJson<PublicationsSummary>("/api/insights/publications");
}

export function fetchPeopleSummary() {
  return getJson<PeopleSummary>("/api/insights/people");
}

export function fetchDuplicateAuthorCandidates() {
  return getJson<DuplicateAuthorCandidate[]>("/api/authors/duplicates");
}

export async function recomputeDuplicateAuthorCandidates() {
  const response = await apiFetch("/api/authors/duplicates/recompute", {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error("No se pudieron recalcular los duplicados");
  }
  return response.json() as Promise<DuplicateAuthorCandidate[]>;
}

export function fetchProjectsSummary() {
  return getJson<ProjectsSummary>("/api/insights/projects");
}

export function fetchPropertySummary() {
  return getJson<PropertySummary>("/api/insights/property");
}

export function fetchReportsSummary() {
  return getJson<ReportsSummary>("/api/insights/reports");
}

export function fetchEngagementSummary() {
  return getJson<EngagementSummary>("/api/insights/engagement");
}

export function fetchAwardsSummary() {
  return getJson<AwardsSummary>("/api/insights/awards");
}

export function fetchThesesSummary() {
  return getJson<ThesesSummary>("/api/insights/theses");
}

export function fetchManualImportSchema() {
  return getJson<ManualImportSchemaResponse>("/api/uploads/manual/schema");
}

export async function sendAssistantMessage(payload: {
  messages: AssistantMessage[];
  active_tab: string;
  top_k?: number;
}): Promise<AssistantChatResponse> {
  // El chat envía el historial completo visible para permitir respuestas multi-turno.
  const response = await apiFetch("/api/assistant/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json() as Promise<AssistantChatResponse>;
}

export function fetchAssistantStatus() {
  return getJson<AssistantStatusResponse>("/api/assistant/status");
}

export async function reindexAssistant() {
  const response = await apiFetch("/api/assistant/reindex", {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json() as Promise<AssistantStatusResponse>;
}

export async function submitExcelUpload(body: FormData): Promise<UploadResult> {
  // El backend espera multipart/form-data con el fichero original.
  const response = await apiFetch("/api/uploads/excel", {
    method: "POST",
    body,
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json() as Promise<UploadResult>;
}

export async function submitManualImport(payload: {
  sheet: string;
  values: Record<string, string>;
}): Promise<UploadResult> {
  // La carga manual usa el mismo pipeline ETL que Excel, pero enviando JSON.
  const response = await apiFetch("/api/uploads/manual", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json() as Promise<UploadResult>;
}

export async function deletePublication(publicationId: number): Promise<void> {
  const response = await apiFetch(`/api/publications/${publicationId}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    throw new Error("No se pudo eliminar la publicación");
  }
}

export async function mergeDuplicateAuthorCandidate(candidateId: number, keepPersonId: number): Promise<void> {
  const response = await apiFetch(`/api/authors/duplicates/${candidateId}/merge`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ keep_person_id: keepPersonId }),
  });
  if (!response.ok) {
    throw new Error("No se pudo fusionar el duplicado");
  }
}

export async function rejectDuplicateAuthorCandidate(candidateId: number, note?: string): Promise<void> {
  const response = await apiFetch(`/api/authors/duplicates/${candidateId}/reject`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ note }),
  });
  if (!response.ok) {
    throw new Error("No se pudo descartar el duplicado");
  }
}

export async function keepIncompleteAuthorCandidate(candidateId: number): Promise<void> {
  const response = await apiFetch(`/api/authors/duplicates/${candidateId}/keep`, {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error("No se pudo conservar el autor");
  }
}

export async function discardIncompleteAuthorCandidate(candidateId: number): Promise<void> {
  const response = await apiFetch(`/api/authors/duplicates/${candidateId}/discard`, {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error("No se pudo eliminar el autor");
  }
}
