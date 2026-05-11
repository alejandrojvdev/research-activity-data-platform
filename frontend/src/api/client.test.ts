import { afterEach, describe, expect, it, vi } from "vitest";

import {
  fetchPublicationsSummary,
  sendAssistantMessage,
  submitExcelUpload,
  submitManualImport,
} from "./client";

function jsonResponse(payload: unknown, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("API client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("loads publications summary from the dashboard endpoint", async () => {
    const payload = {
      metrics: {
        total_publications: 1,
        publication_types: 1,
        unique_authors: 1,
        collaborative_publications: 0,
      },
      type_stats: [],
      year_stats: [],
      author_stats: [],
      collaboration_stats: [],
      rows: [],
    };
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(payload));
    vi.stubGlobal("fetch", fetchMock);

    await expect(fetchPublicationsSummary()).resolves.toEqual(payload);

    expect(fetchMock).toHaveBeenCalledWith("/api/insights/publications");
  });

  it("posts assistant messages with JSON body and propagates the response", async () => {
    const payload = {
      messages: [{ role: "user" as const, content: "Top autores" }],
      active_tab: "Publicaciones",
      top_k: 4,
    };
    const responsePayload = {
      answer: "Resultado",
      mode: "sql" as const,
      sql_used: "SELECT 1",
      sources: [],
      warnings: [],
      suggested_followups: [],
    };
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(responsePayload));
    vi.stubGlobal("fetch", fetchMock);

    await expect(sendAssistantMessage(payload)).resolves.toEqual(responsePayload);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/assistant/chat",
      expect.objectContaining({
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }),
    );
  });

  it("posts manual imports through the ETL endpoint", async () => {
    const responsePayload = {
      load_id: 7,
      filename: "Entrada manual - PUBLICACIONES",
      inserted_rows: 1,
      sheet_summaries: [],
      issues: [],
    };
    const payload = {
      sheet: "PUBLICACIONES",
      values: {
        "titulo_publicacion*": "Articulo A",
        "tipo_publicacion*": "Libro nacional",
      },
    };
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(responsePayload));
    vi.stubGlobal("fetch", fetchMock);

    await expect(submitManualImport(payload)).resolves.toEqual(responsePayload);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/uploads/manual",
      expect.objectContaining({
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }),
    );
  });

  it("uses backend detail messages for failed Excel uploads", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ detail: "Solo se admiten ficheros Excel .xlsx." }, 400)),
    );

    await expect(submitExcelUpload(new FormData())).rejects.toThrow("Solo se admiten ficheros Excel .xlsx.");
  });

  it("turns failed mutation responses into actionable errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("fallo remoto", { status: 500 })));

    await expect(sendAssistantMessage({ messages: [], active_tab: "Autores" })).rejects.toThrow("fallo remoto");
  });
});
