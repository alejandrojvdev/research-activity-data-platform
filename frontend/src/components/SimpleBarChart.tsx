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

type SimpleBarChartProps<T extends Record<string, unknown>> = {
  data: T[];
  xKey: keyof T & string;
  yKey: keyof T & string;
  color: string;
  seriesName: string;
  xAxisLabel: string;
  yAxisLabel: string;
  height?: number;
  xAxisHeight?: number;
  xTickAngle?: number;
  xTickTextAnchor?: "start" | "middle" | "end";
};

export function SimpleBarChart<T extends Record<string, unknown>>({
  data,
  xKey,
  yKey,
  color,
  seriesName,
  xAxisLabel,
  yAxisLabel,
  height = 300,
  xAxisHeight = 58,
  xTickAngle = 0,
  xTickTextAnchor = "middle",
}: SimpleBarChartProps<T>) {
  return (
    <div className="chart-area" style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 18, left: 10, bottom: 8 }}>
          <CartesianGrid stroke={CHART_GRID} strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey={xKey}
            height={xAxisHeight}
            tickLine={false}
            axisLine={{ stroke: CHART_AXIS_LINE }}
            tick={{ fill: CHART_AXIS, fontSize: 12 }}
            tickMargin={10}
            angle={xTickAngle}
            textAnchor={xTickTextAnchor}
            interval="preserveStartEnd"
            minTickGap={12}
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
            allowDecimals={false}
            width={58}
            tickLine={false}
            axisLine={{ stroke: CHART_AXIS_LINE }}
            tick={{ fill: CHART_AXIS, fontSize: 12 }}
            label={{
              value: yAxisLabel,
              angle: -90,
              position: "insideLeft",
              fill: CHART_AXIS,
              fontSize: 12,
              fontWeight: 600,
              dy: 44,
            }}
          />
          <Tooltip
            contentStyle={CHART_TOOLTIP_STYLE}
            cursor={CHART_CURSOR_STYLE}
            itemStyle={CHART_TOOLTIP_ITEM_STYLE}
            labelStyle={CHART_TOOLTIP_LABEL_STYLE}
          />
          <Legend verticalAlign="bottom" height={28} iconType="circle" wrapperStyle={CHART_LEGEND_STYLE} />
          <Bar dataKey={yKey} name={seriesName} fill={color} radius={[7, 7, 0, 0]} maxBarSize={48} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
