import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

import {
  CHART_CURSOR_STYLE,
  CHART_PALETTE,
  CHART_TOOLTIP_ITEM_STYLE,
  CHART_TOOLTIP_LABEL_STYLE,
  CHART_TOOLTIP_STYLE,
} from "../utils/chartTheme";

type DonutChartProps<T extends Record<string, unknown>> = {
  data: T[];
  nameKey: keyof T & string;
  valueKey: keyof T & string;
  seriesName: string;
};

function formatLegendLabel(value: unknown) {
  return String(value ?? "Sin especificar");
}

export function DonutChart<T extends Record<string, unknown>>({
  data,
  nameKey,
  valueKey,
  seriesName,
}: DonutChartProps<T>) {
  return (
    <div className="chart-area pie-layout">
      <div className="pie-chart-figure">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey={valueKey}
              nameKey={nameKey}
              name={seriesName}
              innerRadius={62}
              outerRadius={96}
              paddingAngle={2}
              stroke="rgba(255, 255, 255, 0.94)"
              strokeWidth={2}
            >
              {data.map((entry, index) => (
                <Cell key={`${String(entry[nameKey])}-${index}`} fill={CHART_PALETTE[index % CHART_PALETTE.length]} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={CHART_TOOLTIP_STYLE}
              cursor={CHART_CURSOR_STYLE}
              itemStyle={CHART_TOOLTIP_ITEM_STYLE}
              labelStyle={CHART_TOOLTIP_LABEL_STYLE}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
      <div className="legend-panel" aria-label={`Leyenda de ${seriesName}`}>
        <p>Leyenda</p>
        <ul className="legend-list">
          {data.map((entry, index) => (
            <li key={`${String(entry[nameKey])}-${index}`}>
              <span className="legend-dot" style={{ backgroundColor: CHART_PALETTE[index % CHART_PALETTE.length] }} />
              <span className="legend-label">{formatLegendLabel(entry[nameKey])}</span>
              <strong className="legend-value">{String(entry[valueKey] ?? 0)}</strong>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
