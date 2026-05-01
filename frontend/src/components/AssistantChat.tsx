import { FormEvent, MouseEvent, useEffect, useMemo, useRef, useState } from "react";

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

type ChatSession = {
  id: string;
  title: string;
  messages: ChatEntry[];
  activeTab: string;
  createdAt: number;
  updatedAt: number;
};

const ASSISTANT_CHATS_STORAGE_KEY = "hulat-assistant-chats";
const ASSISTANT_ACTIVE_CHAT_STORAGE_KEY = "hulat-assistant-active-chat";
const DEFAULT_CHAT_TITLE = "Nuevo chat";
const MAX_CHAT_TITLE_LENGTH = 54;
const MAX_STORED_CHATS = 40;

function createId(prefix: string) {
  const randomId = globalThis.crypto?.randomUUID?.();
  return randomId ? `${prefix}-${randomId}` : `${prefix}-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function buildChatTitle(messages: ChatEntry[]) {
  const firstQuestion = messages.find((message) => message.role === "user")?.content.replace(/\s+/g, " ").trim();
  if (!firstQuestion) {
    return DEFAULT_CHAT_TITLE;
  }
  return firstQuestion.length > MAX_CHAT_TITLE_LENGTH ? `${firstQuestion.slice(0, MAX_CHAT_TITLE_LENGTH - 3)}...` : firstQuestion;
}

function createChatSession(activeTab: string): ChatSession {
  const now = Date.now();
  return {
    id: createId("chat"),
    title: DEFAULT_CHAT_TITLE,
    messages: [],
    activeTab,
    createdAt: now,
    updatedAt: now,
  };
}

function isChatEntry(value: unknown): value is ChatEntry {
  if (!value || typeof value !== "object") {
    return false;
  }

  const entry = value as Partial<ChatEntry>;
  return (
    typeof entry.id === "string" &&
    (entry.role === "user" || entry.role === "assistant") &&
    typeof entry.content === "string"
  );
}

function normalizeTimestamp(value: unknown, fallback: number) {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

function normalizeStoredChat(value: unknown, activeTab: string, index: number): ChatSession | null {
  if (!value || typeof value !== "object") {
    return null;
  }

  const rawChat = value as Partial<ChatSession>;
  if (typeof rawChat.id !== "string") {
    return null;
  }

  const messages = Array.isArray(rawChat.messages) ? rawChat.messages.filter(isChatEntry) : [];
  const createdAt = normalizeTimestamp(rawChat.createdAt, Date.now() - index);
  const updatedAt = normalizeTimestamp(rawChat.updatedAt, createdAt);
  const title = typeof rawChat.title === "string" && rawChat.title.trim() ? rawChat.title : buildChatTitle(messages);

  return {
    id: rawChat.id,
    title,
    messages,
    activeTab: typeof rawChat.activeTab === "string" ? rawChat.activeTab : activeTab,
    createdAt,
    updatedAt,
  };
}

function loadStoredChats(activeTab: string): ChatSession[] {
  if (typeof window === "undefined") {
    return [createChatSession(activeTab)];
  }

  try {
    const stored = window.localStorage.getItem(ASSISTANT_CHATS_STORAGE_KEY);
    if (!stored) {
      return [createChatSession(activeTab)];
    }

    const parsed = JSON.parse(stored) as unknown;
    if (!Array.isArray(parsed)) {
      return [createChatSession(activeTab)];
    }

    const chats = parsed
      .map((chat, index) => normalizeStoredChat(chat, activeTab, index))
      .filter((chat): chat is ChatSession => chat !== null);

    return chats.length > 0 ? chats : [createChatSession(activeTab)];
  } catch {
    return [createChatSession(activeTab)];
  }
}

function loadStoredActiveChatId() {
  if (typeof window === "undefined") {
    return null;
  }
  return window.localStorage.getItem(ASSISTANT_ACTIVE_CHAT_STORAGE_KEY);
}

function sortChatsByActivity(chats: ChatSession[]) {
  return [...chats].sort((left, right) => right.updatedAt - left.updatedAt);
}

function formatChatTimestamp(timestamp: number) {
  return new Intl.DateTimeFormat("es-ES", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(timestamp));
}

function countUserMessages(messages: ChatEntry[]) {
  return messages.filter((message) => message.role === "user").length;
}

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
  const [chats, setChats] = useState<ChatSession[]>(() => loadStoredChats(activeTab));
  const [activeChatId, setActiveChatId] = useState<string | null>(() => loadStoredActiveChatId());
  const [input, setInput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSending, setIsSending] = useState(false);
  const [sendingChatId, setSendingChatId] = useState<string | null>(null);
  const [isLoadingStatus, setIsLoadingStatus] = useState(false);
  const [isReindexing, setIsReindexing] = useState(false);
  const [status, setStatus] = useState<AssistantStatusResponse | null>(null);
  const threadRef = useRef<HTMLDivElement | null>(null);

  const sortedChats = useMemo(() => sortChatsByActivity(chats), [chats]);
  const activeChat = useMemo(
    () => chats.find((chat) => chat.id === activeChatId) ?? sortedChats[0] ?? null,
    [activeChatId, chats, sortedChats],
  );
  const activeMessages = activeChat?.messages ?? [];
  const activeChatStableId = activeChat?.id ?? null;
  const sendingInActiveChat = isSending && sendingChatId === activeChatStableId;

  useEffect(() => {
    if (activeChatStableId && activeChatStableId !== activeChatId) {
      setActiveChatId(activeChatStableId);
    }
  }, [activeChatId, activeChatStableId]);

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }

    try {
      const storedChats = sortChatsByActivity(chats).slice(0, MAX_STORED_CHATS);
      window.localStorage.setItem(ASSISTANT_CHATS_STORAGE_KEY, JSON.stringify(storedChats));
    } catch {
      // El historial sigue funcionando en memoria aunque el navegador bloquee localStorage.
    }
  }, [chats]);

  useEffect(() => {
    if (typeof window === "undefined" || !activeChatStableId) {
      return;
    }

    try {
      window.localStorage.setItem(ASSISTANT_ACTIVE_CHAT_STORAGE_KEY, activeChatStableId);
    } catch {
      // No es crítico si no se puede recordar el chat activo entre recargas.
    }
  }, [activeChatStableId]);

  useEffect(() => {
    if (!threadRef.current) {
      return;
    }

    threadRef.current.scrollTo({
      top: threadRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [activeChatStableId, activeMessages.length, sendingInActiveChat]);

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

  function updateChatMessages(chatId: string, messages: ChatEntry[], tab: string) {
    const now = Date.now();
    setChats((currentChats) =>
      currentChats.map((chat) =>
        chat.id === chatId
          ? {
              ...chat,
              messages,
              activeTab: tab,
              title: buildChatTitle(messages),
              updatedAt: now,
            }
          : chat,
      ),
    );
  }

  function handleNewChat() {
    const nextChat = createChatSession(activeTab);
    setChats((currentChats) => [nextChat, ...currentChats]);
    setActiveChatId(nextChat.id);
    setInput("");
    setError(null);
  }

  function handleSelectChat(chatId: string) {
    setActiveChatId(chatId);
    setInput("");
    setError(null);
  }

  function handleDeleteChat(event: MouseEvent<HTMLButtonElement>, chatId: string) {
    event.stopPropagation();
    if (sendingChatId === chatId) {
      return;
    }

    setChats((currentChats) => {
      if (currentChats.length <= 1) {
        return [createChatSession(activeTab)];
      }

      return currentChats.filter((chat) => chat.id !== chatId);
    });
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = input.trim();
    if (!content || isSending || !activeChat) {
      return;
    }

    const userMessage: ChatEntry = {
      id: createId("message"),
      role: "user",
      content,
    };
    const targetChatId = activeChat.id;
    const nextMessages = [...activeChat.messages, userMessage];

    updateChatMessages(targetChatId, nextMessages, activeTab);
    setInput("");
    setError(null);
    setIsSending(true);
    setSendingChatId(targetChatId);

    try {
      // Se envía el historial visible para permitir continuidad conversacional.
      const response = await sendAssistantMessage({
        messages: buildRequestMessages(nextMessages),
        active_tab: activeTab,
        top_k: 8,
      });
      const assistantMessage: ChatEntry = {
        id: createId("message"),
        role: "assistant",
        content: response.answer,
        meta: response,
      };
      updateChatMessages(targetChatId, [...nextMessages, assistantMessage], activeTab);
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
      setSendingChatId(null);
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

  const inputDisabled = isSending || status?.openai_configured === false || !activeChat;
  const userMessageCount = countUserMessages(activeMessages);
  const activeChatSubtitle =
    userMessageCount === 0 ? "Sin mensajes" : userMessageCount === 1 ? "1 pregunta" : `${userMessageCount} preguntas`;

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
          <div className="assistant-layout">
            <section className="assistant-history" aria-label="Historial de chats">
              <div className="assistant-history-header">
                <div>
                  <h2>Historial</h2>
                  <span>{sortedChats.length} chats</span>
                </div>
                <button className="assistant-ghost-button assistant-new-chat-button" type="button" onClick={handleNewChat}>
                  Nuevo chat
                </button>
              </div>

              <div className="assistant-chat-list">
                {sortedChats.map((chat) => {
                  const isActive = chat.id === activeChatStableId;
                  const chatQuestionCount = countUserMessages(chat.messages);
                  const chatMeta =
                    sendingChatId === chat.id
                      ? "Respondiendo..."
                      : chatQuestionCount === 0
                        ? "Sin mensajes"
                        : `${chatQuestionCount} ${chatQuestionCount === 1 ? "pregunta" : "preguntas"}`;

                  return (
                    <div key={chat.id} className={isActive ? "assistant-chat-item active" : "assistant-chat-item"}>
                      <button
                        className="assistant-chat-select"
                        type="button"
                        aria-current={isActive ? "true" : undefined}
                        onClick={() => handleSelectChat(chat.id)}
                      >
                        <span className="assistant-chat-title">{chat.title}</span>
                        <span className="assistant-chat-meta">{chatMeta}</span>
                        <span className="assistant-chat-date">{formatChatTimestamp(chat.updatedAt)}</span>
                      </button>
                      <button
                        className="assistant-chat-delete"
                        type="button"
                        aria-label={`Eliminar chat: ${chat.title}`}
                        title="Eliminar chat"
                        disabled={sendingChatId === chat.id}
                        onClick={(event) => handleDeleteChat(event, chat.id)}
                      >
                        Eliminar
                      </button>
                    </div>
                  );
                })}
              </div>
            </section>

            <section className="assistant-conversation" aria-label="Chat activo">
              <header className="assistant-header">
                <div className="assistant-header-copy">
                  <h2>{activeChat?.title ?? "Asistente"}</h2>
                  <span>{activeChatSubtitle}</span>
                </div>

                <div className="assistant-header-actions">
                  <button className="assistant-ghost-button" type="button" onClick={() => void handleReindex()} disabled={isReindexing}>
                    {isReindexing ? "Reindexando..." : "Reindexar"}
                  </button>
                  <button className="assistant-ghost-button" type="button" onClick={() => setIsOpen(false)}>
                    Cerrar
                  </button>
                </div>
              </header>

              <div className="assistant-thread" ref={threadRef}>
                {activeMessages.length === 0 ? (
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
                  activeMessages.map((message) => (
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

                {sendingInActiveChat ? (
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
                    <span>{isLoadingStatus ? "Cargando..." : sendingInActiveChat ? "Respondiendo..." : activeTab}</span>
                    <button className="topbar-import-button" type="submit" disabled={inputDisabled || !input.trim()}>
                      {isSending ? "Enviando..." : "Enviar"}
                    </button>
                  </div>
                </div>
              </form>
            </section>
          </div>
        </aside>
      ) : null}
    </>
  );
}
