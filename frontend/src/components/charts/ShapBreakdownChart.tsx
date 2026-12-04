import React from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  ResponsiveContainer,
  Cell,
} from "recharts";
import { useTheme } from "../../context/ThemeContext";
import type { ShapDriver } from "../../types/veriflow";

interface Props {
  drivers: ShapDriver[];
}

export const ShapBreakdownChart: React.FC<Props> = ({ drivers }) => {
  const { isDark } = useTheme();
  const data = drivers.slice(0, 8).map((d) => ({
    name: `${d.label} (${d.feature_value})`,
    shap: d.shap_value,
    direction: d.direction,
  }));

  if (!data.length) {
    return <p className="text-sm text-slate-500 dark:text-slate-400">No SHAP drivers available.</p>;
  }

  const axisColor = isDark ? "#94A3B8" : "#475569";
  const labelColor = isDark ? "#E2E8F0" : "#1E293B";
  const gridColor = isDark ? "rgba(148,163,184,0.12)" : "rgba(15,23,42,0.08)";

  return (
    <div className="w-full h-72">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 6, right: 24, left: 10, bottom: 6 }}>
          <CartesianGrid stroke={gridColor} horizontal={false} />
          <XAxis
            type="number"
            stroke={axisColor}
            tick={{ fontSize: 11, fill: axisColor }}
            tickFormatter={(v) => v.toFixed(2)}
          />
          <YAxis
            type="category"
            dataKey="name"
            width={185}
            tick={{ fontSize: 11, fill: labelColor }}
          />
          <ReferenceLine x={0} stroke={isDark ? "rgba(255,255,255,0.28)" : "rgba(15,23,42,0.25)"} />
          <Tooltip
            contentStyle={{
              backgroundColor: isDark ? "#0B1220" : "#FFFFFF",
              border: `1px solid ${isDark ? "rgba(148,163,184,0.25)" : "#E2E8F0"}`,
              borderRadius: "10px",
              fontSize: "12px",
              color: isDark ? "#F8FAFC" : "#0F172A",
            }}
            formatter={(value: number) => [`${value >= 0 ? "+" : ""}${value.toFixed(4)}`, "SHAP Impact"]}
          />
          <Bar dataKey="shap" radius={[4, 4, 4, 4]} isAnimationActive={false}>
            {data.map((entry, idx) => (
              <Cell
                key={idx}
                fill={
                  entry.shap >= 0
                    ? isDark ? "#EF4444" : "#DC2626"
                    : isDark ? "#10B981" : "#059669"
                }
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};
