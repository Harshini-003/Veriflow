import React from "react";
import { motion } from "framer-motion";
import { useTheme } from "../../context/ThemeContext";
import type { DecisionType, PredictionResult } from "../../types/veriflow";
import { AnimatedCounter } from "../common/AnimatedCounter";

interface RiskGaugeProps {
  score: number;
  probability: number;
  scoreKind: PredictionResult["score_kind"];
  decision: DecisionType;
}

export const RiskGauge: React.FC<RiskGaugeProps> = ({ score, probability, scoreKind, decision }) => {
  const { isDark } = useTheme();
  const clamped = Math.max(0, Math.min(100, score));
  const radius = 80;
  const circumference = Math.PI * radius;
  const dashOffset = circumference - (clamped / 100) * circumference;

  const strokeColor =
    decision === "APPROVE"
      ? isDark ? "#10B981" : "#059669"
      : decision === "REVIEW"
      ? isDark ? "#F59E0B" : "#D97706"
      : isDark ? "#EF4444" : "#DC2626";

  const isAlert = decision === "BLOCK";

  return (
    <div className="relative flex flex-col items-center justify-center py-3">
      {isAlert && (
        <motion.div
          initial={{ scale: 0.85, opacity: 0.4 }}
          animate={{ scale: [0.95, 1.12, 0.95], opacity: [0.35, 0.12, 0.35] }}
          transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
          className="pointer-events-none absolute w-48 h-28 rounded-full bg-red-500/25 blur-xl"
        />
      )}

      <div className="relative w-60 h-32 flex items-end justify-center">
        <svg viewBox="0 0 200 115" className="w-full h-full overflow-visible">
          <path
            d="M 20 100 A 80 80 0 0 1 180 100"
            fill="none"
            stroke={isDark ? "rgba(148,163,184,0.16)" : "rgba(15,23,42,0.1)"}
            strokeWidth="14"
            strokeLinecap="round"
          />
          <motion.path
            d="M 20 100 A 80 80 0 0 1 180 100"
            fill="none"
            stroke={strokeColor}
            strokeWidth="14"
            strokeLinecap="round"
            strokeDasharray={circumference}
            initial={{ strokeDashoffset: circumference }}
            animate={{ strokeDashoffset: dashOffset }}
            transition={{ duration: 0.7, ease: "easeOut" }}
          />
        </svg>
        <div className="absolute bottom-1 flex flex-col items-center">
          <span
            className="font-mono text-4xl font-bold tabular-nums tracking-tight"
            style={{ color: strokeColor }}
          >
            <AnimatedCounter value={clamped} decimals={1} durationMs={550} />
          </span>
          <span className="text-[11px] font-medium uppercase tracking-widest text-slate-500 dark:text-slate-400">
            Risk score / 100
          </span>
        </div>
      </div>
      <p className="mt-1 text-center text-xs text-slate-600 dark:text-slate-300">
        {scoreKind === "normalized_anomaly"
          ? `Normalized anomaly score ${probability.toFixed(3)} / 1`
          : `Uncalibrated model probability ${(probability * 100).toFixed(1)}%`}
      </p>
    </div>
  );
};
