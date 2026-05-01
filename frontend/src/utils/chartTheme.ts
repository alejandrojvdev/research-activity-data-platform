// Paleta centralizada para mantener coherencia visual entre todas las pestañas.
export const CHART_PRIMARY = "#0a5fa5";
export const CHART_SECONDARY = "#00a0a8";
export const CHART_TERTIARY = "#e0a12a";
export const CHART_QUATERNARY = "#d65f4a";
export const CHART_QUINARY = "#7b6fd3";
export const CHART_SENARY = "#4f8f5b";
export const CHART_AXIS = "var(--chart-axis)";
export const CHART_AXIS_LINE = "var(--chart-axis-line)";
export const CHART_GRID = "var(--chart-grid)";

export const CHART_PALETTE = [
  CHART_PRIMARY,
  CHART_SECONDARY,
  CHART_TERTIARY,
  CHART_QUATERNARY,
  CHART_QUINARY,
  CHART_SENARY,
];

export const CHART_TOOLTIP_STYLE = {
  border: "1px solid var(--chart-tooltip-border)",
  borderRadius: "8px",
  background: "var(--chart-tooltip-bg)",
  boxShadow: "var(--shadow-float)",
  color: "var(--text-strong)",
  fontSize: "0.86rem",
};

export const CHART_TOOLTIP_LABEL_STYLE = {
  color: "var(--text-strong)",
  fontWeight: 700,
};

export const CHART_TOOLTIP_ITEM_STYLE = {
  color: "var(--text-strong)",
  fontWeight: 600,
};

export const CHART_CURSOR_STYLE = {
  fill: "var(--chart-cursor)",
};

export const CHART_LEGEND_STYLE = {
  color: "var(--text-soft)",
  fontSize: "0.78rem",
  paddingTop: "6px",
};
