import React from "react";
import { CheckCircle2, AlertTriangle, ShieldAlert } from "lucide-react";
import type { DecisionType } from "../../types/veriflow";

interface Props {
  decision: DecisionType;
  size?: "sm" | "md";
}

export const DecisionBadge: React.FC<Props> = ({ decision, size = "md" }) => {
  const styles: Record<DecisionType, string> = {
    APPROVE:
      "bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border-emerald-500/35",
    REVIEW:
      "bg-amber-500/12 text-amber-700 dark:text-amber-300 border-amber-500/35",
    BLOCK:
      "bg-red-500/12 text-red-700 dark:text-red-300 border-red-500/40",
  };

  const Icon = decision === "APPROVE" ? CheckCircle2 : decision === "REVIEW" ? AlertTriangle : ShieldAlert;
  const pad = size === "sm" ? "px-2.5 py-0.5 text-[11px]" : "px-3.5 py-1 text-xs";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-semibold tracking-wider uppercase ${styles[decision]} ${pad}`}
    >
      <Icon className="h-3.5 w-3.5" />
      {decision}
    </span>
  );
};
