import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  CHART_AXIS,
  CHART_AXIS_LINE,
  CHART_CURSOR_STYLE,
  CHART_GRID,
  CHART_LEGEND_STYLE,
  CHART_TOOLTIP_ITEM_STYLE,
  CHART_TOOLTIP_LABEL_STYLE,
  CHART_TOOLTIP_STYLE,
} from "../utils/chartTheme";

type HorizontalBarChartProps<T extends Record<string, unknown>> = {
  data: T[];
  valueKey: keyof T & string;
  labelKey: keyof T & string;
  color: string;
  seriesName: string;
  xAxisLabel: string;
  yAxisLabel: string;
  minHeight?: number;
  rowHeight?: number;
  labelWidth?: number;
};

function truncateLabel(value: unknown, maxLength = 24) {
  const text = String(value ?? "Sin especificar");
  if (text.length <= maxLength) {
    return text;
  }
  return `${text.slice(0, maxLength - 1)}…`;
}

export function HorizontalBarChart<T extends Record<string, unknown>>({
  data,
  valueKey,
  labelKey,
  color,
  seriesName,
  xAxisLabel,
  yAxisLabel,
  minHeight = 300,
  rowHeight = 34,
  labelWidth = 180,
}: HorizontalBarChartProps<T>) {
  // Ajusta la altura al número de filas para que rankings largos sigan siendo legibles.
  const chartHeight = Math.max(minHeight, data.length * rowHeight + 42);

  return (
    <div className="chart-area dynamic-chart" style={{ height: chartHeight }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 10, right: 20, left: 12, bottom: 8 }}>
          <CartesianGrid stroke={CHART_GRID} strokeDasharray="3 3" horizontal={false} />
          <XAxis
            type="number"
            allowDecimals={false}
            tickLine={false}
            axisLine={{ stroke: CHART_AXIS_LINE }}
            tick={{ fill: CHART_AXIS, fontSize: 12 }}
            height={48}
            label={{
              value: xAxisLabel,
              position: "insideBottom",
              offset: -2,
              fill: CHART_AXIS,
              fontSize: 12,
              fontWeight: 600,
            }}
          />
          <YAxis
            type="category"
            dataKey={labelKey}
            width={labelWidth}
            tickLine={false}
            axisLine={{ stroke: CHART_AXIS_LINE }}
            tick={{ fill: CHART_AXIS, fontSize: 12 }}
            tickMargin={6}
            interval={0}
            tickFormatter={(value) => truncateLabel(value)}
            label={{
              value: yAxisLabel,
              angle: -90,
              position: "insideLeft",
              fill: CHART_AXIS,
              fontSize: 12,
              fontWeight: 600,
              dy: 48,
            }}
          />
          <Tooltip
            contentStyle={CHART_TOOLTIP_STYLE}
            cursor={CHART_CURSOR_STYLE}
            itemStyle={CHART_TOOLTIP_ITEM_STYLE}
            labelStyle={CHART_TOOLTIP_LABEL_STYLE}
          />
          <Legend verticalAlign="bottom" height={28} iconType="circle" wrapperStyle={CHART_LEGEND_STYLE} />
          <Bar dataKey={valueKey} name={seriesName} fill={color} radius={[0, 7, 7, 0]} maxBarSize={26} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
