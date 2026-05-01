import { FormEvent, useEffect, useState } from "react";

import {
  fetchAssistantStatus,
  reindexAssistant,
  sendAssistantMessage,
  type AssistantChatResponse,
  type AssistantMessage,
  type AssistantStatusResponse,
} from "../api/client";

type AssistantChatProps = {
  activeTab: string;
};

type ChatEntry = {
  id: string;
  role: "user" | "assistant";
  content: string;
  meta?: AssistantChatResponse;
};

function buildRequestMessages(entries: ChatEntry[]): AssistantMessage[] {
  // El backend no necesita metadata de UI, solo rol y contenido textual.
  return entries.map((entry) => ({
    role: entry.role,
    content: entry.content,
  }));
}

export function AssistantChat({ activeTab }: AssistantChatProps) {
  // Drawer conversacional que contextualiza cada pregunta con la pestaña activa.
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatEntry[]>([]);
  const [input, setInput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSending, setIsSending] = useState(false);
  const [isLoadingStatus, setIsLoadingStatus] = useState(false);
  const [isReindexing, setIsReindexing] = useState(false);
  const [status, setStatus] = useState<AssistantStatusResponse | null>(null);

  useEffect(() => {
    if (!isOpen) {
      return;
    }

    let cancelled = false;

    async function loadStatus() {
      setIsLoadingStatus(true);
      try {
        const nextStatus = await fetchAssistantStatus();
        if (!cancelled) {
          setStatus(nextStatus);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "No se pudo consultar el estado del asistente");
        }
      } finally {
        if (!cancelled) {
          setIsLoadingStatus(false);
        }
      }
    }

    void loadStatus();
    return () => {
      cancelled = true;
    };
  }, [isOpen]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = input.trim();
    if (!content || isSending) {
      return;
    }

    const userMessage: ChatEntry = {
      id: `${Date.now()}-user`,
      role: "user",
      content,
    };
    const nextMessages = [...messages, userMessage];

    setMessages(nextMessages);
    setInput("");
    setError(null);
    setIsSending(true);

    try {
      // Se envía el historial visible para permitir continuidad conversacional.
      const response = await sendAssistantMessage({
        messages: buildRequestMessages(nextMessages),
        active_tab: activeTab,
        top_k: 8,
      });
      setMessages((current) => [
        ...current,
        {
          id: `${Date.now()}-assistant`,
          role: "assistant",
          content: response.answer,
          meta: response,
        },
      ]);
      setStatus((current) =>
        current
          ? {
              ...current,
              ready: current.ready || response.sources.length > 0,
            }
          : current,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo enviar la consulta al asistente");
    } finally {
      setIsSending(false);
    }
  }

  async function handleReindex() {
    // Permite regenerar el índice semántico desde la propia UI.
    setIsReindexing(true);
    setError(null);
    try {
      const nextStatus = await reindexAssistant();
      setStatus(nextStatus);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo reconstruir el índice");
    } finally {
      setIsReindexing(false);
    }
  }

  const inputDisabled = isSending || status?.openai_configured === false;

  return (
    <>
      <button
        className={isOpen ? "assistant-toggle assistant-toggle-hidden" : "assistant-toggle"}
        type="button"
        onClick={() => setIsOpen((current) => !current)}
      >
        Asistente IA
      </button>

      {isOpen ? (
        <aside className="assistant-drawer" aria-label="Asistente conversacional">
          <header className="assistant-header">
            <div className="assistant-header-copy">
              <h2>Asistente</h2>
            </div>

            <div className="assistant-header-actions">
              <button className="assistant-ghost-button" type="button" onClick={() => setMessages([])}>
                Nuevo chat
              </button>
              <button className="assistant-ghost-button" type="button" onClick={() => void handleReindex()} disabled={isReindexing}>
                {isReindexing ? "Reindexando..." : "Reindexar"}
              </button>
              <button className="assistant-ghost-button" type="button" onClick={() => setIsOpen(false)}>
                Cerrar
              </button>
            </div>
          </header>

          <div className="assistant-thread">
            {messages.length === 0 ? (
              <div className="assistant-empty">
                <h3>¿En qué puedo ayudarte?</h3>
                <p>Pregunta sobre publicaciones, autores, proyectos, premios, informes, actividades o TFEs.</p>
                <div className="assistant-suggestion-grid">
                  <button type="button" onClick={() => setInput("¿Qué autores tienen más publicaciones?")}>
                    ¿Qué autores tienen más publicaciones?
                  </button>
                  <button type="button" onClick={() => setInput("Resume la actividad de divulgación más reciente")}>
                    Resume la actividad de divulgación más reciente
                  </button>
                  <button
                    type="button"
                    onClick={() => setInput("¿Qué insights relevantes puedes sacar de premios, publicaciones y proyectos?")}
                  >
                    ¿Qué insights relevantes puedes sacar de premios, publicaciones y proyectos?
                  </button>
                </div>
              </div>
            ) : (
              messages.map((message) => (
                <article
                  key={message.id}
                  className={
                    message.role === "assistant"
                      ? "assistant-message assistant-message-assistant"
                      : "assistant-message assistant-message-user"
                  }
                >
                  <div className="assistant-message-body">
                    <p>{message.content}</p>
                  </div>

                  {message.meta ? (
                    <div className="assistant-message-footer">
                      <div className="assistant-message-tools">
                        <span className="assistant-mode-chip">{message.meta.mode.toUpperCase()}</span>

                        {message.meta.sources.length > 0 ? (
                          <details className="assistant-disclosure">
                            <summary>Fuentes ({message.meta.sources.length})</summary>
                            <div className="assistant-disclosure-panel">
                              {message.meta.sources.map((source) => (
                                <article key={`${source.table}-${source.record_id}-${source.label}`} className="assistant-source-item">
                                  <strong>{source.label}</strong>
                                  <small>
                                    {source.table}
                                    {source.record_id ? ` | ${source.record_id}` : ""}
                                  </small>
                                  <p>{source.snippet}</p>
                                </article>
                              ))}
                            </div>
                          </details>
                        ) : null}

                        {message.meta.sql_used ? (
                          <details className="assistant-disclosure">
                            <summary>Consulta SQL</summary>
                            <div className="assistant-disclosure-panel assistant-sql-panel">
                              <pre>{message.meta.sql_used}</pre>
                            </div>
                          </details>
                        ) : null}
                      </div>

                      {message.meta.warnings.length > 0 ? <p className="assistant-warning">{message.meta.warnings[0]}</p> : null}

                      {message.meta.suggested_followups.length > 0 ? (
                        <div className="assistant-followups">
                          {message.meta.suggested_followups.map((followup) => (
                            <button key={followup} type="button" onClick={() => setInput(followup)}>
                              {followup}
                            </button>
                          ))}
                        </div>
                      ) : null}
                    </div>
                  ) : null}
                </article>
              ))
            )}

            {isSending ? (
              <article className="assistant-message assistant-message-assistant">
                <div className="assistant-message-body assistant-thinking">
                  <span />
                  <span />
                  <span />
                </div>
              </article>
            ) : null}
          </div>

          {error ? <p className="inline-error assistant-inline-note">{error}</p> : null}
          {status?.openai_configured === false ? (
            <p className="assistant-inline-note">Falta configurar `OPENAI_API_KEY` en el backend.</p>
          ) : null}

          <form className="assistant-form" onSubmit={handleSubmit}>
            <div className="assistant-composer">
              <textarea
                className="assistant-input"
                value={input}
                onChange={(event) => setInput(event.target.value)}
                placeholder="Escribe tu pregunta..."
                disabled={inputDisabled}
              />
              <div className="assistant-composer-footer">
                <span>{isLoadingStatus ? "Cargando..." : activeTab}</span>
                <button className="topbar-import-button" type="submit" disabled={isSending || !input.trim()}>
                  {isSending ? "Enviando..." : "Enviar"}
                </button>
              </div>
            </div>
          </form>
        </aside>
      ) : null}
    </>
  );
}
