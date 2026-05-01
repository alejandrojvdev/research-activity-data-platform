export function safeNumber(value: number | string | null | undefined) {
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : 0;
  }
  if (typeof value === "string") {
    const normalized = value.replace(/\./g, "").replace(",", ".").replace(/[^\d.-]/g, "");
    const parsed = Number(normalized);
    return Number.isFinite(parsed) ? parsed : 0;
  }
  return 0;
}

export function percentValue(part: number, total: number) {
  if (!total) {
    return 0;
  }
  return (part / total) * 100;
}

export function formatPercent(part: number, total: number, digits = 0) {
  if (!total) {
    return "0 %";
  }
  return `${percentValue(part, total).toFixed(digits)} %`;
}

export function formatDecimal(value: number, digits = 1) {
  if (!Number.isFinite(value)) {
    return "0";
  }
  return value.toLocaleString("es-ES", {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits,
  });
}

export function formatCompactNumber(value: number) {
  return value.toLocaleString("es-ES", {
    notation: value >= 10000 ? "compact" : "standard",
    maximumFractionDigits: 1,
  });
}

export function formatCurrencyCompact(value: number) {
  if (!value) {
    return "0 €";
  }
  return value.toLocaleString("es-ES", {
    style: "currency",
    currency: "EUR",
    notation: Math.abs(value) >= 10000 ? "compact" : "standard",
    maximumFractionDigits: 1,
  });
}

export function latestYear(entries: Array<{ year: number | null }>) {
  const years = entries.map((entry) => entry.year).filter((year): year is number => typeof year === "number");
  return years.length > 0 ? Math.max(...years) : null;
}

export function firstYear(entries: Array<{ year: number | null }>) {
  const years = entries.map((entry) => entry.year).filter((year): year is number => typeof year === "number");
  return years.length > 0 ? Math.min(...years) : null;
}

export function yearSpanLabel(entries: Array<{ year: number | null }>) {
  const first = firstYear(entries);
  const latest = latestYear(entries);
  if (first === null || latest === null) {
    return "Sin serie temporal";
  }
  if (first === latest) {
    return `${first}`;
  }
  return `${first}-${latest}`;
}
