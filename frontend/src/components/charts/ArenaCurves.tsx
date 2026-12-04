import React from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { useTheme } from "../../context/ThemeContext";
import type { ArenaModel } from "../../types/veriflow";

const MODEL_COLORS: Record<string, string> = {
  xgboost: "#10B981",
  random_forest: "#06B6D4",
  logistic_regression: "#F59E0B",
  isolation_forest: "#EF4444",
};

function mergeCurveData(models: ArenaModel[], kind: "roc" | "pr"): Record<string, number>[] {
  const grid = Array.from({ length: 21 }, (_, i) => Number((i * 0.05).toFixed(2)));
  return grid.map((xVal) => {
    const row: Record<string, number> = { x: xVal };
    for (const m of models) {
      const xs = kind === "roc" ? m.roc_curve.fpr : m.pr_curve.recall;
      const ys = kind === "roc" ? m.roc_curve.tpr : m.pr_curve.precision;
      if (!xs.length) continue;
      let bestIdx = 0;
      let bestDiff = Infinity;
      for (let i = 0; i < xs.length; i++) {
        const diff = Math.abs(xs[i] - xVal);
        if (diff < bestDiff) {
          bestDiff = diff;
          bestIdx = i;
        }
      }
      row[m.model_key] = ys[bestIdx];
    }
    return row;
  });
}

export const ArenaCurves: React.FC<{ models: ArenaModel[] }> = ({ models }) => {
  const { isDark } = useTheme();
  const rocData = mergeCurveData(models, "roc");
  const prData = mergeCurveData(models, "pr");

  const axisColor = isDark ? "#94A3B8" : "#475569";
  const gridColor = isDark ? "rgba(148,163,184,0.12)" : "rgba(15,23,42,0.08)";
  const tooltipStyle = {
    backgroundColor: isDark ? "#0B1220" : "#FFFFFF",
    border: `1px solid ${isDark ? "rgba(148,163,184,0.25)" : "#E2E8F0"}`,
    borderRadius: "10px",
    fontSize: "12px",
    color: isDark ? "#F8FAFC" : "#0F172A",
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div className="vf-card vf-card-interactive p-5">
        <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100 mb-3">
          Precision–Recall Curve Overlay (Primary Imbalance Metric)
        </h3>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={prData}>
              <CartesianGrid stroke={gridColor} />
              <XAxis
                dataKey="x"
                stroke={axisColor}
                tick={{ fontSize: 11, fill: axisColor }}
                label={{ value: "Recall", position: "insideBottom", offset: -3, fill: axisColor, fontSize: 11 }}
              />
              <YAxis
                domain={[0, 1]}
                stroke={axisColor}
                tick={{ fontSize: 11, fill: axisColor }}
                label={{ value: "Precision", angle: -90, position: "insideLeft", fill: axisColor, fontSize: 11 }}
              />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: "12px" }} />
              {models.map((m) => (
                <Line
                  key={m.model_key}
                  type="monotone"
                  dataKey={m.model_key}
                  name={`${m.display_name} (${m.pr_auc.toFixed(3)})`}
                  stroke={MODEL_COLORS[m.model_key] || "#9CA3AF"}
                  strokeWidth={2.5}
                  dot={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="vf-card vf-card-interactive p-5">
        <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100 mb-3">
          ROC Curve Overlay (Sensitivity vs. False Positive Rate)
        </h3>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={rocData}>
              <CartesianGrid stroke={gridColor} />
              <XAxis
                dataKey="x"
                stroke={axisColor}
                tick={{ fontSize: 11, fill: axisColor }}
                label={{ value: "False Positive Rate", position: "insideBottom", offset: -3, fill: axisColor, fontSize: 11 }}
              />
              <YAxis
                domain={[0, 1]}
                stroke={axisColor}
                tick={{ fontSize: 11, fill: axisColor }}
                label={{ value: "True Positive Rate", angle: -90, position: "insideLeft", fill: axisColor, fontSize: 11 }}
              />
              <Tooltip contentStyle={tooltipStyle} />
              <Legend wrapperStyle={{ fontSize: "12px" }} />
              {models.map((m) => (
                <Line
                  key={m.model_key}
                  type="monotone"
                  dataKey={m.model_key}
                  name={`${m.display_name} (${m.roc_auc.toFixed(3)})`}
                  stroke={MODEL_COLORS[m.model_key] || "#9CA3AF"}
                  strokeWidth={2.5}
                  dot={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};
