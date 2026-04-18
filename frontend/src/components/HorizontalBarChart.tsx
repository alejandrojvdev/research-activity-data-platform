import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

type HorizontalBarChartProps<T extends Record<string, unknown>> = {
  data: T[];
  valueKey: keyof T & string;
  labelKey: keyof T & string;
  color: string;
  minHeight?: number;
  rowHeight?: number;
  labelWidth?: number;
};

function truncateLabel(value: unknown, maxLength = 24) {
  const text = String(value ?? "");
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
  minHeight = 300,
  rowHeight = 34,
  labelWidth = 180,
}: HorizontalBarChartProps<T>) {
  // Ajusta la altura al numero de filas para que rankings largos sigan siendo legibles.
  const chartHeight = Math.max(minHeight, data.length * rowHeight);

  return (
    <div className="chart-area dynamic-chart" style={{ height: chartHeight }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 8, right: 12, left: 12, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" horizontal={false} />
          <XAxis type="number" allowDecimals={false} />
          <YAxis
            type="category"
            dataKey={labelKey}
            width={labelWidth}
            tickLine={false}
            axisLine={false}
            tickMargin={6}
            interval={0}
            tickFormatter={(value) => truncateLabel(value)}
          />
          <Tooltip />
          <Bar dataKey={valueKey} fill={color} radius={[0, 8, 8, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
