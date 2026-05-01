export function formatDate(value: string | null | undefined) {
  // Intenta formatear fechas ISO devueltas por la API para presentación local.
  if (!value) {
    return "-";
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }
  return parsed.toLocaleDateString("es-ES");
}

export function truncate(value: string | null | undefined, maxLength = 120) {
  if (!value) {
    return "-";
  }
  if (value.length <= maxLength) {
    return value;
  }
  return `${value.slice(0, maxLength - 1)}…`;
}

export function formatText(value: string | null | undefined) {
  // Uniformiza nulos y cadenas vacías en tablas y tarjetas.
  if (!value) {
    return "-";
  }
  return value;
}
