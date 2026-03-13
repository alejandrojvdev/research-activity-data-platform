export type Publication = {
  id: number;
  titulo_publicacion: string;
  tipo_publicacion: string;
  anio: number | null;
  editorial: string | null;
  doi: string | null;
};

export type PublicationTypeStat = {
  tipo_publicacion: string;
  total: number;
};

export type PublicationYearStat = {
  anio: number;
  total: number;
};

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`Fallo al cargar ${path}`);
  }
  return response.json() as Promise<T>;
}

export function fetchPublications() {
  return getJson<Publication[]>("/api/publications");
}

export function fetchPublicationTypeStats() {
  return getJson<PublicationTypeStat[]>("/api/publications/stats/types");
}

export function fetchPublicationYearStats() {
  return getJson<PublicationYearStat[]>("/api/publications/stats/years");
}

export async function deletePublication(publicationId: number): Promise<void> {
  const response = await fetch(`/api/publications/${publicationId}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    throw new Error("No se pudo eliminar la publicacion");
  }
}
