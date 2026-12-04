import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Download, Search, ChevronLeft, ChevronRight, Eye } from "lucide-react";
import { fraudApi } from "../services/api";
import type { TransactionAuditItem } from "../types/veriflow";
import { DecisionBadge } from "../components/common/DecisionBadge";
import { AnimatedTabs } from "../components/common/AnimatedTabs";
import { TransactionDrawer } from "../components/ledger/TransactionDrawer";

export const LedgerPage: React.FC = () => {
  const [items, setItems] = useState<TransactionAuditItem[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [decision, setDecision] = useState<"ALL" | "BLOCK" | "REVIEW" | "APPROVE">("ALL");
  const [merchant, setMerchant] = useState("all");
  const [page, setPage] = useState(0);
  const [selected, setSelected] = useState<TransactionAuditItem | null>(null);
  const limit = 12;

  const loadRows = async () => {
    const res = await fraudApi.getTransactions({
      search: search || undefined,
      decision: decision === "ALL" ? undefined : decision,
      merchant_category: merchant === "all" ? undefined : merchant,
      limit,
      offset: page * limit,
    });
    setItems(res.items);
    setTotal(res.total);
  };

  useEffect(() => {
    loadRows();
  }, [search, decision, merchant, page]);

  const handleExport = async () => {
    const blob = await fraudApi.exportCsv({
      search: search || undefined,
      decision: decision === "ALL" ? undefined : decision,
      merchant_category: merchant === "all" ? undefined : merchant,
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "veriflow_audit_ledger.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const totalPages = Math.max(1, Math.ceil(total / limit));

  return (
    <div className="space-y-6">
      <div className="vf-card p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Transaction Audit Ledger
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400 mt-0.5">
            Compliance-grade audit log backed by MySQL/SQLite. Click any row to inspect SHAP & raw JSON.
          </p>
        </div>
        <motion.button
          whileTap={{ scale: 0.97 }}
          onClick={handleExport}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-100 dark:bg-white/5 hover:bg-slate-200/70 dark:hover:bg-white/10 border border-slate-200 dark:border-white/15 text-slate-700 dark:text-slate-200 text-xs font-semibold transition"
        >
          <Download className="h-4 w-4 text-cyan-500" />
          Export CSV
        </motion.button>
      </div>

      <div className="vf-card p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setPage(0);
              setSearch(e.target.value);
            }}
            placeholder="Search TXN ID, merchant, or explanation..."
            className="w-full vf-input pl-9"
          />
        </div>
        <AnimatedTabs
          layoutGroupId="ledger-decision-tabs"
          value={decision}
          onChange={(next) => {
            setPage(0);
            setDecision(next);
          }}
          options={[
            { id: "ALL", label: "All" },
            { id: "BLOCK", label: "BLOCK" },
            { id: "REVIEW", label: "REVIEW" },
            { id: "APPROVE", label: "APPROVE" },
          ]}
        />
        <select
          className="vf-input text-xs"
          value={merchant}
          onChange={(e) => {
            setPage(0);
            setMerchant(e.target.value);
          }}
        >
          <option value="all">All Merchant Categories</option>
          {["grocery", "retail", "dining", "travel", "electronics", "crypto_exchange", "digital_goods", "utilities"].map(
            (m) => (
              <option key={m} value={m}>
                {m}
              </option>
            )
          )}
        </select>
      </div>

      <div className="vf-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-100 dark:bg-white/5 text-slate-600 dark:text-slate-400 uppercase tracking-wider">
              <tr>
                <th className="px-5 py-3">Transaction ID</th>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Amount</th>
                <th className="px-4 py-3">Merchant / Device</th>
                <th className="px-4 py-3">Risk Score</th>
                <th className="px-4 py-3">Decision</th>
                <th className="px-5 py-3 text-right">Inspect</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {items.map((row) => (
                <tr
                  key={row.id}
                  onClick={() => setSelected(row)}
                  className="hover:bg-cyan-500/[0.06] cursor-pointer transition"
                >
                  <td className="px-5 py-3.5 font-mono font-semibold text-slate-900 dark:text-white">
                    {row.transaction_id}
                  </td>
                  <td className="px-4 py-3.5 text-slate-500 dark:text-slate-400">
                    {new Date(row.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3.5 font-mono text-slate-700 dark:text-slate-200">
                    ${row.amount.toFixed(2)}
                  </td>
                  <td className="px-4 py-3.5 text-slate-700 dark:text-slate-300">
                    {row.merchant_category} · <span className="text-slate-400">{row.device_type}</span>
                  </td>
                  <td className="px-4 py-3.5 font-mono font-bold text-slate-900 dark:text-slate-100">
                    {row.risk_score.toFixed(1)}
                  </td>
                  <td className="px-4 py-3.5">
                    <DecisionBadge decision={row.decision} size="sm" />
                  </td>
                  <td className="px-5 py-3.5 text-right">
                    <button className="inline-flex items-center gap-1 text-cyan-600 dark:text-cyan-400 font-semibold hover:underline">
                      <Eye className="h-3.5 w-3.5" />
                      Details
                    </button>
                  </td>
                </tr>
              ))}
              {!items.length && (
                <tr>
                  <td colSpan={7} className="px-5 py-10 text-center text-slate-500 dark:text-slate-400">
                    No matching transactions found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="px-5 py-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
          <span>
            Showing page {page + 1} of {totalPages} ({total} total records)
          </span>
          <div className="flex items-center gap-2">
            <button
              disabled={page === 0}
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              className="p-1.5 rounded-lg bg-slate-100 dark:bg-white/5 border border-slate-200 dark:border-white/10 disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button
              disabled={page + 1 >= totalPages}
              onClick={() => setPage((p) => p + 1)}
              className="p-1.5 rounded-lg bg-slate-100 dark:bg-white/5 border border-slate-200 dark:border-white/10 disabled:opacity-40"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      <TransactionDrawer transaction={selected} onClose={() => setSelected(null)} />
    </div>
  );
};
