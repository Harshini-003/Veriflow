import React from "react";
import { AnimatePresence, motion } from "framer-motion";
import { X, FileCode2, BrainCircuit } from "lucide-react";
import type { TransactionAuditItem } from "../../types/veriflow";
import { DecisionBadge } from "../common/DecisionBadge";
import { ShapBreakdownChart } from "../charts/ShapBreakdownChart";

interface Props {
  transaction: TransactionAuditItem | null;
  onClose: () => void;
}

export const TransactionDrawer: React.FC<Props> = ({ transaction, onClose }) => {
  return (
    <AnimatePresence>
      {transaction && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-40 bg-slate-950/60 backdrop-blur-sm"
          />
          <motion.aside
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", stiffness: 320, damping: 32 }}
            className="fixed right-0 top-0 bottom-0 z-50 w-full max-w-xl bg-white dark:bg-[#0B1120] border-l border-slate-200 dark:border-slate-800 p-6 overflow-y-auto shadow-2xl"
          >
            <div className="flex items-start justify-between border-b border-slate-200 dark:border-slate-800 pb-4 mb-5">
              <div>
                <div className="flex items-center gap-3">
                  <h2 className="font-mono text-lg font-bold text-slate-900 dark:text-white">
                    {transaction.transaction_id}
                  </h2>
                  <DecisionBadge decision={transaction.decision} size="sm" />
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                  {new Date(transaction.created_at).toLocaleString()} · Model{" "}
                  <span className="text-cyan-600 dark:text-cyan-400 font-mono">
                    {transaction.model_version}
                  </span>
                </p>
              </div>
              <button
                onClick={onClose}
                className="p-2 rounded-lg text-slate-500 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-white/10 transition"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="grid grid-cols-3 gap-3 mb-5">
              <div className="rounded-xl bg-slate-100 dark:bg-white/5 border border-slate-200 dark:border-white/10 p-3">
                <span className="text-[11px] uppercase text-slate-500 dark:text-slate-400">Amount</span>
                <div className="font-mono text-lg font-bold text-slate-900 dark:text-white mt-0.5">
                  ${transaction.amount.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                </div>
              </div>
              <div className="rounded-xl bg-slate-100 dark:bg-white/5 border border-slate-200 dark:border-white/10 p-3">
                <span className="text-[11px] uppercase text-slate-500 dark:text-slate-400">Risk Score</span>
                <div className="font-mono text-lg font-bold text-cyan-600 dark:text-cyan-400 mt-0.5">
                  {transaction.risk_score.toFixed(1)} / 100
                </div>
              </div>
              <div className="rounded-xl bg-slate-100 dark:bg-white/5 border border-slate-200 dark:border-white/10 p-3">
                <span className="text-[11px] uppercase text-slate-500 dark:text-slate-400">Merchant</span>
                <div className="text-sm font-semibold text-slate-800 dark:text-slate-200 mt-1 capitalize">
                  {transaction.merchant_category.replace("_", " ")}
                </div>
              </div>
            </div>

            <div className="rounded-xl bg-cyan-500/10 border border-cyan-500/25 p-4 mb-5">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-700 dark:text-cyan-400 mb-1.5">
                <BrainCircuit className="h-4 w-4" />
                SHAP Analyst Reasoning
              </div>
              <p className="text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
                {transaction.plain_english_explanation}
              </p>
            </div>

            <div className="mb-6">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                Feature Risk Contributions
              </h3>
              <ShapBreakdownChart drivers={transaction.shap_drivers} />
            </div>

            <div>
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                <FileCode2 className="h-4 w-4" />
                Raw Transaction JSON Payload
              </div>
              <pre className="rounded-xl bg-slate-900 dark:bg-[#070B14] border border-slate-800 p-4 text-xs font-mono text-emerald-300 overflow-x-auto">
                {JSON.stringify(transaction.payload_json, null, 2)}
              </pre>
            </div>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  );
};
