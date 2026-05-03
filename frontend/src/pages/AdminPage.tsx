import { useEffect, useMemo, useState } from "react";

import {
  fetchAssistantStatus,
  fetchDuplicateAuthorCandidates,
  reindexAssistant,
  type AssistantStatusResponse,
  type AuthUser,
  type DuplicateAuthorCandidate,
} from "../api/client";
import { DataTable } from "../components/DataTable";
import { ImportPanel } from "../components/ImportPanel";
import type { UploadResult } from "../components/importTypes";
import { DuplicateReviewPage } from "./DuplicateReviewPage";

type AdminPageProps = {
  user: AuthUser;
};

type AdminTone = "blue" | "green" | "amber" | "red" | "slate";
type AdminActionId = "duplicates" | "imports" | "assistant" | "users" | "audit" | "governance";

type AdminAction = {
  id: AdminActionId;
  title: string;
  group: string;
  detail: string;
  status: string;
  tone: AdminTone;
  actionLabel: string;
};

function formatDateTime(value: string | null | undefined) {
  if (!value) {
    return "-";
  }

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat("es-ES", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function StatusPill({ tone, children }: { tone: AdminTone; children: string }) {
  return <span className={`admin-status-pill admin-status-pill-${tone}`}>{children}</span>;
}

export function AdminPage({ user }: AdminPageProps) {
  const [activeActionId, setActiveActionId] = useState<AdminActionId | null>(null);
  const [duplicates, setDuplicates] = useState<DuplicateAuthorCandidate[]>([]);
  const [duplicateError, setDuplicateError] = useState<string | null>(null);
  const [assistantStatus, setAssistantStatus] = useState<AssistantStatusResponse | null>(null);
  const [assistantError, setAssistantError] = useState<string | null>(null);
  const [isAssistantLoading, setIsAssistantLoading] = useState(false);
  const [isReindexing, setIsReindexing] = useState(false);
  const [adminRefreshToken, setAdminRefreshToken] = useState(0);
  const [lastUpload, setLastUpload] = useState<UploadResult | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function loadAssistantStatus() {
      setIsAssistantLoading(true);
      try {
        const status = await fetchAssistantStatus();
        if (!cancelled) {
          setAssistantStatus(status);
          setAssistantError(null);
        }
      } catch (error) {
        if (!cancelled) {
          setAssistantError(error instanceof Error ? error.message : "No se pudo consultar el estado del asistente");
        }
      } finally {
        if (!cancelled) {
          setIsAssistantLoading(false);
        }
      }
    }

    void loadAssistantStatus();
    return () => {
      cancelled = true;
    };
  }, [adminRefreshToken]);

  useEffect(() => {
    let cancelled = false;

    async function loadDuplicateSummary() {
      try {
        const duplicateCandidates = await fetchDuplicateAuthorCandidates();
        if (!cancelled) {
          setDuplicates(duplicateCandidates);
          setDuplicateError(null);
        }
      } catch (error) {
        if (!cancelled) {
          setDuplicateError(error instanceof Error ? error.message : "No se pudieron cargar los duplicados");
        }
      }
    }

    void loadDuplicateSummary();
    return () => {
      cancelled = true;
    };
  }, [adminRefreshToken]);

  useEffect(() => {
    if (!activeActionId) {
      return;
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setActiveActionId(null);
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [activeActionId]);

  async function handleReindexAssistant() {
    setIsReindexing(true);
    setAssistantError(null);
    try {
      const status = await reindexAssistant();
      setAssistantStatus(status);
    } catch (error) {
      setAssistantError(error instanceof Error ? error.message : "No se pudo reconstruir el índice del asistente");
    } finally {
      setIsReindexing(false);
    }
  }

  function handleUploadComplete(result: UploadResult) {
    setLastUpload(result);
    setAdminRefreshToken((current) => current + 1);
  }

  const highConfidenceDuplicates = duplicates.filter((row) => row.score >= 0.94).length;
  const incompleteIdentityDuplicates = duplicates.filter((row) => row.id_personal_b === null).length;
  const assistantReadyLabel = assistantStatus?.ready ? "Listo" : assistantStatus?.openai_configured === false ? "Sin API key" : "Pendiente";
  const assistantTone: AdminTone = assistantStatus?.ready ? "green" : assistantStatus?.openai_configured === false ? "red" : "amber";

  const adminActions = useMemo<AdminAction[]>(
    () => [
      {
        id: "duplicates",
        group: "Calidad del dato",
        title: "Autores duplicados",
        detail: `${duplicates.length} candidatos pendientes, ${highConfidenceDuplicates} de alta confianza`,
        status: duplicateError ? "Error" : duplicates.length > 0 ? "Requiere revisión" : "Sin pendientes",
        tone: duplicateError ? "red" : duplicates.length > 0 ? "amber" : "green",
        actionLabel: "Abrir revisión",
      },
      {
        id: "imports",
        group: "Ingestión",
        title: "Importación de datos",
        detail: "Excel y formularios manuales centralizados fuera del dashboard investigador",
        status: lastUpload ? "Carga reciente" : "Disponible",
        tone: lastUpload ? "green" : "blue",
        actionLabel: "Abrir importación",
      },
      {
        id: "assistant",
        group: "Asistente IA",
        title: "Índice semántico",
        detail: `${assistantStatus?.document_count ?? 0} documentos indexados`,
        status: isReindexing ? "Reindexando" : assistantReadyLabel,
        tone: assistantTone,
        actionLabel: "Gestionar índice",
      },
      {
        id: "users",
        group: "Accesos",
        title: "Usuarios y roles",
        detail: "Roles admin/investigador y activación de cuentas",
        status: "Diseño visual",
        tone: "slate",
        actionLabel: "Ver usuarios",
      },
      {
        id: "audit",
        group: "Auditoría",
        title: "Historial de cargas",
        detail: "Seguimiento de cargas, incidencias y reprocesados",
        status: lastUpload ? "Actualizado" : "Sin carga reciente",
        tone: lastUpload ? "green" : "slate",
        actionLabel: "Ver auditoría",
      },
      {
        id: "governance",
        group: "Gobierno del dato",
        title: "Borrados y recuperación",
        detail: "Revisión futura de operaciones destructivas sobre registros",
        status: "Futuro",
        tone: "slate",
        actionLabel: "Abrir diseño",
      },
    ],
    [
      assistantReadyLabel,
      assistantStatus?.document_count,
      assistantTone,
      duplicateError,
      duplicates.length,
      highConfidenceDuplicates,
      isReindexing,
      lastUpload,
    ],
  );

  const activeAction = adminActions.find((action) => action.id === activeActionId) ?? null;

  const userRows = [
    {
      name: user.full_name || "Usuario actual",
      email: user.email,
      role: user.role,
      status: user.is_active ? "Activo" : "Inactivo",
      access: "Sesión autenticada",
      updatedAt: formatDateTime(user.updated_at ?? user.created_at),
    },
    {
      name: "Coordinación HULAT",
      email: "coordinacion@inf.uc3m.es",
      role: "admin",
      status: "Pendiente",
      access: "Gestión futura",
      updatedAt: "-",
    },
    {
      name: "Personal investigador",
      email: "investigador@inf.uc3m.es",
      role: "investigador",
      status: "Pendiente",
      access: "Consulta de dashboard",
      updatedAt: "-",
    },
  ];

  const auditRows = lastUpload
    ? [
        {
          id: String(lastUpload.load_id),
          filename: lastUpload.filename,
          source: "Interfaz admin",
          inserted: String(lastUpload.inserted_rows),
          issues: String(lastUpload.issues.length),
          status: lastUpload.issues.length > 0 ? "Con incidencias" : "Completada",
        },
      ]
    : [
        {
          id: "-",
          filename: "Sin cargas en esta sesión",
          source: "stg.load_audit",
          inserted: "-",
          issues: "-",
          status: "Pendiente de consulta",
        },
      ];

  const governanceRows = [
    {
      area: "Borrado de publicaciones",
      state: "Diseño futuro",
      action: "Revisar antes de eliminar",
    },
    {
      area: "Restauración de registros",
      state: "Diseño futuro",
      action: "Recuperar desde auditoría",
    },
    {
      area: "Operaciones destructivas",
      state: "Diseño futuro",
      action: "Requerir confirmación admin",
    },
  ];

  function renderModalContent(actionId: AdminActionId) {
    if (actionId === "duplicates") {
      return <DuplicateReviewPage refreshToken={adminRefreshToken} onCandidatesChange={setDuplicates} />;
    }

    if (actionId === "imports") {
      return <ImportPanel onUploadComplete={handleUploadComplete} />;
    }

    if (actionId === "assistant") {
      return (
        <div className="admin-modal-stack">
          <section className="admin-assistant-summary">
            <article>
              <span>Estado</span>
              <strong>{assistantReadyLabel}</strong>
            </article>
            <article>
              <span>Documentos</span>
              <strong>{assistantStatus?.document_count ?? 0}</strong>
            </article>
            <article>
              <span>Última indexación</span>
              <strong>{formatDateTime(assistantStatus?.last_indexed_at)}</strong>
            </article>
            <article>
              <span>Modelo</span>
              <strong>{assistantStatus?.chat_model ?? "-"}</strong>
            </article>
          </section>
          {isAssistantLoading ? <p className="inline-loading">Comprobando asistente...</p> : null}
          {assistantError ? <p className="inline-error">{assistantError}</p> : null}
          <div className="admin-modal-actions">
            <button
              className="topbar-import-button"
              type="button"
              disabled={isReindexing || assistantStatus?.openai_configured === false}
              onClick={() => void handleReindexAssistant()}
            >
              {isReindexing ? "Reindexando..." : "Reindexar asistente"}
            </button>
          </div>
        </div>
      );
    }

    if (actionId === "users") {
      return (
        <DataTable
          title="Usuarios y accesos"
          rows={userRows}
          columns={[
            { key: "name", label: "Usuario", render: (row) => row.name },
            { key: "email", label: "Email", render: (row) => row.email },
            { key: "role", label: "Rol", render: (row) => row.role },
            { key: "status", label: "Estado", render: (row) => row.status },
            { key: "access", label: "Acceso", render: (row) => row.access },
            { key: "updated", label: "Actualizado", render: (row) => row.updatedAt },
            {
              key: "actions",
              label: "Acciones",
              render: () => (
                <div className="admin-table-actions">
                  <button className="secondary-button" type="button" disabled>
                    Cambiar rol
                  </button>
                  <button className="secondary-button" type="button" disabled>
                    Activar
                  </button>
                </div>
              ),
            },
          ]}
        />
      );
    }

    if (actionId === "audit") {
      return (
        <DataTable
          title="Auditoría de importaciones"
          rows={auditRows}
          columns={[
            { key: "id", label: "Carga", render: (row) => row.id },
            { key: "filename", label: "Origen", render: (row) => row.filename },
            { key: "source", label: "Canal", render: (row) => row.source },
            { key: "inserted", label: "Insertadas", render: (row) => row.inserted },
            { key: "issues", label: "Incidencias", render: (row) => row.issues },
            { key: "status", label: "Estado", render: (row) => row.status },
            {
              key: "actions",
              label: "Acciones",
              render: () => (
                <div className="admin-table-actions">
                  <button className="secondary-button" type="button" disabled>
                    Ver detalle
                  </button>
                  <button className="secondary-button" type="button" disabled>
                    Reprocesar
                  </button>
                </div>
              ),
            },
          ]}
        />
      );
    }

    return (
      <DataTable
        title="Borrados y recuperación"
        rows={governanceRows}
        columns={[
          { key: "area", label: "Área", render: (row) => row.area },
          { key: "state", label: "Estado", render: (row) => row.state },
          { key: "action", label: "Acción prevista", render: (row) => row.action },
          {
            key: "controls",
            label: "Controles",
            render: () => (
              <div className="admin-table-actions">
                <button className="secondary-button" type="button" disabled>
                  Revisar
                </button>
                <button className="danger-button" type="button" disabled>
                  Eliminar
                </button>
              </div>
            ),
          },
        ]}
      />
    );
  }

  return (
    <section className="dashboard-page admin-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">Administración</p>
          <h2>Acciones administrativas</h2>
        </div>
        {assistantError ? <p className="inline-error">{assistantError}</p> : null}
        {duplicateError ? <p className="inline-error">{duplicateError}</p> : null}
      </div>

      <article className="card admin-actions-panel full-span" aria-label="Acciones administrativas">
        <div className="admin-action-list">
          {adminActions.map((action) => (
            <div className="admin-action-item" key={action.id}>
              <div className="admin-action-copy">
                <p className="admin-action-kicker">{action.group}</p>
                <h3>{action.title}</h3>
                <p>{action.detail}</p>
              </div>
              <div className="admin-action-footer">
                <StatusPill tone={action.tone}>{action.status}</StatusPill>
                <button className="secondary-button" type="button" onClick={() => setActiveActionId(action.id)}>
                  {action.actionLabel}
                </button>
              </div>
            </div>
          ))}
        </div>
      </article>

      {activeAction ? (
        <div className="dashboard-modal-backdrop" role="presentation" onClick={() => setActiveActionId(null)}>
          <section
            className="dashboard-modal admin-action-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="admin-action-title"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="dashboard-modal-header">
              <div>
                <p className="eyebrow">{activeAction.group}</p>
                <h2 id="admin-action-title">{activeAction.title}</h2>
              </div>
              <button className="dialog-close" type="button" onClick={() => setActiveActionId(null)}>
                Cerrar
              </button>
            </div>
            <div className="admin-action-modal-body">{renderModalContent(activeAction.id)}</div>
          </section>
        </div>
      ) : null}
    </section>
  );
}
