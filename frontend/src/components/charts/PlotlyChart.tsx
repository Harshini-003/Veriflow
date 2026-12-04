import React, { useEffect, useRef } from "react";
import Plotly from "plotly.js-dist-min";
import { useTheme } from "../../context/ThemeContext";

interface PlotlyChartProps {
  data: Record<string, unknown>[];
  layout?: Record<string, unknown>;
  className?: string;
}

export const PlotlyChart: React.FC<PlotlyChartProps> = ({ data, layout, className = "w-full h-72" }) => {
  const { isDark } = useTheme();
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const axisGrid = isDark ? "rgba(148,163,184,0.12)" : "rgba(15,23,42,0.08)";
    const zeroLine = isDark ? "rgba(148,163,184,0.24)" : "rgba(15,23,42,0.16)";
    const textColor = isDark ? "#CBD5E1" : "#334155";
    const plotBg = isDark ? "rgba(7,11,20,0.45)" : "rgba(248,250,252,0.85)";

    const mergedLayout: Record<string, unknown> = {
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: plotBg,
      font: { family: "Plus Jakarta Sans, Inter, sans-serif", color: textColor, size: 11 },
      margin: { l: 48, r: 20, t: 28, b: 42 },
      ...layout,
      xaxis: {
        gridcolor: axisGrid,
        zerolinecolor: zeroLine,
        tickfont: { color: textColor },
        titlefont: { color: textColor },
        ...((layout?.xaxis as Record<string, unknown>) || {}),
      },
      yaxis: {
        gridcolor: axisGrid,
        zerolinecolor: zeroLine,
        tickfont: { color: textColor },
        titlefont: { color: textColor },
        ...((layout?.yaxis as Record<string, unknown>) || {}),
      },
    };

    Plotly.newPlot(el, data, mergedLayout, { responsive: true, displayModeBar: false });
    return () => {
      Plotly.purge(el);
    };
  }, [data, layout, isDark]);

  return <div ref={containerRef} className={className} />;
};
