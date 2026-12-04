import React from "react";
import { motion } from "framer-motion";
import type { LucideIcon } from "lucide-react";
import { AnimatedCounter } from "./AnimatedCounter";

interface KpiCardProps {
  title: string;
  value: string;
  numericValue?: number;
  decimals?: number;
  prefix?: string;
  suffix?: string;
  delta?: string;
  deltaTone?: "safe" | "warn" | "danger" | "neutral";
  icon: LucideIcon;
  accentColor?: string;
  index?: number;
}

export const KpiCard: React.FC<KpiCardProps> = ({
  title,
  value,
  numericValue,
  decimals = 0,
  prefix = "",
  suffix = "",
  delta,
  deltaTone = "neutral",
  icon: Icon,
  accentColor = "text-cyan-600 dark:text-cyan-400",
  index = 0,
}) => {
  const deltaClass = {
    safe: "text-emerald-700 dark:text-emerald-300 bg-emerald-500/10 border-emerald-500/30",
    warn: "text-amber-700 dark:text-amber-300 bg-amber-500/10 border-amber-500/30",
    danger: "text-red-700 dark:text-red-300 bg-red-500/10 border-red-500/30",
    neutral: "text-slate-600 dark:text-slate-300 bg-slate-100 dark:bg-white/5 border-slate-200 dark:border-white/10",
  }[deltaTone];

  const glowClass = {
    safe: "from-emerald-500/15",
    warn: "from-amber-500/15",
    danger: "from-red-500/15",
    neutral: "from-cyan-500/12",
  }[deltaTone];

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.28, delay: index * 0.05 }}
      whileHover={{ y: -3 }}
      className="vf-card vf-card-interactive relative overflow-hidden p-5 flex flex-col justify-between gap-3"
    >
      <div
        className={`pointer-events-none absolute -top-10 -right-10 h-28 w-28 rounded-full bg-gradient-to-br ${glowClass} to-transparent blur-2xl`}
      />
      <div className="relative flex items-center justify-between">
        <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          {title}
        </span>
        <div className={`p-2 rounded-xl bg-slate-100 dark:bg-white/5 border border-slate-200 dark:border-white/10 ${accentColor}`}>
          <Icon className="h-4 w-4" />
        </div>
      </div>
      <div className="relative font-mono text-2xl font-bold tracking-tight text-slate-900 dark:text-white tabular-nums">
        {numericValue !== undefined ? (
          <AnimatedCounter value={numericValue} decimals={decimals} prefix={prefix} suffix={suffix} />
        ) : (
          value
        )}
      </div>
      {delta && (
        <div className="relative">
          <span className={`inline-flex items-center px-2.5 py-0.5 rounded-md border text-[11px] font-medium ${deltaClass}`}>
            {delta}
          </span>
        </div>
      )}
    </motion.div>
  );
};
