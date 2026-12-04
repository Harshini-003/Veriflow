import React, { useEffect, useMemo, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  FileUp,
  Download,
  Play,
  AlertTriangle,
  Cpu,
  ShieldAlert,
  BarChart3,
  Search,
  Eye,
  X,
  BrainCircuit,
  FileCode2,
  CheckCircle2,
} from "lucide-react";
import { datasetApi } from "../services/api";
import type {
  CsvProfileResponse,
  DatasetAnalysisResponse,
  DatasetBatchRowItem,
  DatasetBatchHistoryItem,
} from "../types/veriflow";
import { KpiCard } from "../components/common/KpiCard";
import { AnimatedTabs } from "../components/common/AnimatedTabs";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ShapBreakdownChart } from "../components/charts/ShapBreakdownChart";

const MODE_LABELS: Record<string, string> = {
  standard_batch: "Standard Schema Batch Scoring",
  custom_supervised: "Custom Dataset Auto-Train (XGBoost/RF + MLflow)",
  unlabeled_anomaly: "Unlabeled Anomaly Detection (Isolation Forest)",
};

export const UploadAnalyzePage: React.FC = () => {
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [profile, setProfile] = useState<CsvProfileResponse | null>(null);
  const [selectedTarget, setSelectedTarget] = useState<string>("__NONE__");
  const [analysis, setAnalysis] = useState<DatasetAnalysisResponse | null>(null);
  const [profiling, setProfiling] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [tierFilter, setTierFilter] = useState<"ALL" | "HIGH" | "MEDIUM">("ALL");
  const [search, setSearch] = useState("");
  const [history, setHistory] = useState<DatasetBatchHistoryItem[]>([]);
  const [historyError, setHistoryError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    datasetApi.getHistory().then((batches) => {
      if (!cancelled) setHistory(batches);
    }).catch(() => {
      if (!cancelled) setHistoryError(true);
    });
    return () => { cancelled = true; };
  }, [analysis?.batch_id]);

  const openBatch = async (batchId: string) => {
    try {
      setError(null);
      setAnalysis(await datasetApi.getBatchDetails(batchId));
    } catch {
      setError("This analysis could not be opened.");
    }
  };

  const removeBatch = async (batchId: string) => {
    if (!window.confirm("Delete this analysis and its saved result rows?")) return;
    try {
      setError(null);
      await datasetApi.deleteBatch(batchId);
      setHistory((batches) => batches.filter((batch) => batch.batch_id !== batchId));
      if (analysis?.batch_id === batchId) setAnalysis(null);
    } catch {
      setError("This analysis could not be deleted.");
    }
  };

  const [selectedRow, setSelectedRow] = useState<DatasetBatchRowItem | null>(null);

  const handleFileSelected = async (chosen: File) => {
    setError(null);
    setAnalysis(null);
    if (!chosen.name.toLowerCase().endsWith(".csv")) {
      setError("Please upload a valid .csv file.");
      return;
    }
    if (chosen.size > 50 * 1024 * 1024) {
      setError("File exceeds 50 MB maximum limit.");
      return;
    }

    setFile(chosen);
    setProfiling(true);
    try {
      const prof = await datasetApi.profileCsv(chosen);
      setProfile(prof);
      setSelectedTarget(prof.detected_target ?? "__NONE__");
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setError(msg || "Unable to profile CSV file.");
      setProfile(null);
    } finally {
      setProfiling(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const dropped = e.dataTransfer.files?.[0];
    if (dropped) {
      handleFileSelected(dropped);
    }
  };

  const handleRunDetection = async () => {
    if (!file) return;
    setError(null);
    setRunning(true);
    try {
      const isNoLabel = selectedTarget === "__NONE__";
      const mode =
        profile?.standard_schema_match &&
        selectedTarget === (profile.detected_target ?? "__NONE__")
          ? "auto"
          : isNoLabel
          ? "unlabeled_anomaly"
          : "custom_supervised";

      const result = await datasetApi.uploadAnalyzeCsv(
        file,
        mode,
        isNoLabel ? null : selectedTarget
      );
      setAnalysis(result);
      setTierFilter("ALL");
      setSearch("");
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setError(msg || "Detection pipeline failed for this dataset.");
    } finally {
      setRunning(false);
    }
  };

  const handleDownloadResults = async () => {
    if (!analysis) return;
    const blob = await datasetApi.exportBatchCsv(analysis.batch_id);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `veriflow_scored_${analysis.filename}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const filteredRows = useMemo(() => {
    if (!analysis) return [];
    return analysis.rows.filter((r) => {
      if (tierFilter === "HIGH" && r.risk_tier !== "HIGH") return false;
      if (tierFilter === "MEDIUM" && r.risk_tier !== "MEDIUM") return false;
      if (search.trim()) {
        const q = search.trim().toLowerCase();
        const hay = `${r.row_identifier} ${r.decision} ${r.plain_english_explanation}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [analysis, tierFilter, search]);

  const histogram = analysis?.histogram ?? [];
  const globalDrivers = analysis?.global_drivers.slice(0, 8) ?? [];

  return (
    <div className="space-y-6">
      <div className="vf-card p-6 flex flex-wrap items-center justify-between gap-4 relative overflow-hidden">
        <div className="pointer-events-none absolute -right-12 -top-12 h-40 w-40 rounded-full bg-gradient-to-br from-cyan-500/15 to-indigo-500/15 blur-3xl" />
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Dataset Studio & Universal CSV Analyzer
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
            Upload any transaction, retail billing, or tabular CSV for batch fraud scoring, auto-training, or anomaly detection.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <a
            href="/api/datasets/templates/credit_card"
            download="veriflow_sample_credit_card.csv"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-100 dark:bg-white/5 hover:bg-slate-200/70 dark:hover:bg-white/10 border border-slate-200 dark:border-white/15 text-xs font-semibold text-slate-700 dark:text-slate-200 transition"
          >
            <Download className="h-3.5 w-3.5 text-emerald-500" />
            Download Sample Credit Card CSV
          </a>
          <a
            href="/api/datasets/templates/retail_billing"
            download="veriflow_sample_retail_billing.csv"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-100 dark:bg-white/5 hover:bg-slate-200/70 dark:hover:bg-white/10 border border-slate-200 dark:border-white/15 text-xs font-semibold text-slate-700 dark:text-slate-200 transition"
          >
            <Download className="h-3.5 w-3.5 text-cyan-500" />
            Download Sample Retail Billing CSV
          </a>
        </div>
      </div>

      {error && (
        <div className="rounded-xl bg-red-500/12 border border-red-500/40 px-4 py-3 text-xs text-red-700 dark:text-red-300 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Drag & Drop Uploader */}
      <motion.div
        whileHover={{ scale: 1.003 }}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={`vf-card p-8 border-2 border-dashed transition text-center ${
          dragging
            ? "border-cyan-500 bg-cyan-500/10"
            : "border-slate-300 dark:border-slate-700 hover:border-cyan-500/60"
        }`}
      >
        <input
          id="csv-file-input"
          type="file"
          accept=".csv,text/csv"
          className="hidden"
          onChange={(e) => {
            const chosen = e.target.files?.[0];
            if (chosen) handleFileSelected(chosen);
          }}
        />
        <label htmlFor="csv-file-input" className="cursor-pointer flex flex-col items-center gap-3">
          <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-cyan-500/20 to-indigo-500/20 border border-cyan-500/35 flex items-center justify-center text-cyan-600 dark:text-cyan-400">
            <FileUp className="h-6 w-6" />
          </div>
          <div>
            <div className="text-sm font-semibold text-slate-900 dark:text-white">
              {file
                ? `Loaded: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`
                : "Drag & drop any CSV dataset here, or click to browse"}
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Supports standard Credit Card / IEEE-CIS schemas and arbitrary custom tabular CSVs up to 50 MB
            </div>
          </div>
        </label>
      </motion.div>

      {profiling && (
        <div className="vf-card p-4 text-xs text-cyan-600 dark:text-cyan-300 flex items-center gap-2">
          <div className="h-3.5 w-3.5 rounded-full border-2 border-cyan-500 border-t-transparent animate-spin" />
          Profiling CSV schema, missing values, and target label candidates...
        </div>
      )}

      {/* Schema Profile & Preview */}
      <section className="vf-card p-5" aria-labelledby="dataset-history-heading">
        <h2 id="dataset-history-heading" className="font-display font-semibold">Dataset history</h2>
        {historyError && <p className="text-sm text-[var(--vf-text-muted)]">History could not be loaded.</p>}
        {!historyError && history.length === 0 && <p className="text-sm text-[var(--vf-text-muted)]">No saved analyses.</p>}
        <ul className="mt-2 divide-y divide-[var(--vf-border)]">
          {history.map((batch) => (
            <li key={batch.batch_id} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <button type="button" className="text-left font-medium underline" onClick={() => void openBatch(batch.batch_id)}>
                {batch.filename} <span className="text-sm text-[var(--vf-text-muted)]">({batch.row_count} rows)</span>
              </button>
              <button type="button" className="vf-secondary text-sm" onClick={() => void removeBatch(batch.batch_id)}
                aria-label={`Delete analysis for ${batch.filename}`}>Delete</button>
            </li>
          ))}
        </ul>
      </section>

      {profile && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="vf-card p-6 space-y-5"
        >
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 dark:border-slate-800 pb-4">
            <div>
              <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">
                Auto-Schema Profile · {profile.filename}
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                {profile.row_count.toLocaleString()} rows × {profile.column_count} columns ·{" "}
                <span className="text-cyan-600 dark:text-cyan-400 font-semibold">
                  {MODE_LABELS[profile.recommended_mode] ?? profile.recommended_mode}
                </span>
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <div>
                <label className="block text-[10px] uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1">
                  Target Label / Mode
                </label>
                <select
                  className="vf-input text-xs py-2"
                  value={selectedTarget}
                  onChange={(e) => setSelectedTarget(e.target.value)}
                >
                  <option value="__NONE__">Auto-Detect Anomalies (No Label)</option>
                  {profile.columns
                    .filter((c) => c.unique_count >= 2 && c.unique_count <= 5)
                    .map((c) => (
                      <option key={c.name} value={c.name}>
                        Target Label: {c.name} ({c.unique_count} classes)
                      </option>
                    ))}
                </select>
              </div>

              <motion.button
                whileTap={{ scale: 0.97 }}
                onClick={handleRunDetection}
                disabled={running}
                className="mt-4 inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-600 to-indigo-600 hover:from-cyan-500 hover:to-indigo-500 text-white text-sm font-semibold shadow-lg shadow-cyan-600/20 transition"
              >
                <Play className="h-4 w-4" />
                {running ? "Running Detection & SHAP..." : "Run Full Detection"}
              </motion.button>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            {profile.columns.map((c) => (
              <span
                key={c.name}
                className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-white/5 border border-slate-200 dark:border-white/10 text-[11px] text-slate-700 dark:text-slate-300"
              >
                <span className="font-mono font-semibold text-slate-900 dark:text-white">{c.name}</span>{" "}
                <span className="text-slate-500 dark:text-slate-400">
                  ({c.kind}, {c.missing_pct}% null)
                </span>
              </span>
            ))}
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
              Dataset Preview (First 10 Rows)
            </h3>
            <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-100 dark:bg-white/5 text-slate-600 dark:text-slate-400">
                  <tr>
                    {profile.columns.slice(0, 10).map((c) => (
                      <th key={c.name} className="px-3 py-2 font-mono">
                        {c.name}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {profile.preview_rows.map((row, i) => (
                    <tr key={i} className="hover:bg-slate-50 dark:hover:bg-white/[0.03]">
                      {profile.columns.slice(0, 10).map((c) => (
                        <td
                          key={c.name}
                          className="px-3 py-2 text-slate-700 dark:text-slate-300 font-mono whitespace-nowrap"
                        >
                          {row[c.name] !== null && row[c.name] !== undefined ? String(row[c.name]) : "—"}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </motion.div>
      )}

      {/* Results Dashboard */}
      {analysis && (
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-emerald-500/12 border border-emerald-500/30 px-4 py-3 text-xs text-emerald-700 dark:text-emerald-300">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4" />
              Batch <span className="font-mono font-bold">{analysis.batch_id}</span> completed via{" "}
              <span className="font-semibold">{MODE_LABELS[analysis.execution_mode]}</span>
              {analysis.metrics && (
                <span className="ml-2 font-mono">
                  · ROC-AUC {analysis.metrics.roc_auc.toFixed(3)} · PR-AUC {analysis.metrics.pr_auc.toFixed(3)}
                </span>
              )}
            </div>
            <motion.button
              whileTap={{ scale: 0.97 }}
              onClick={handleDownloadResults}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-500/40 font-semibold transition"
            >
              <Download className="h-3.5 w-3.5" />
              Download Results CSV
            </motion.button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <KpiCard
              index={0}
              title="Total Rows Analyzed"
              value={analysis.row_count.toLocaleString()}
              numericValue={analysis.row_count}
              delta={`Avg score: ${analysis.avg_risk_score.toFixed(1)}/100`}
              icon={BarChart3}
            />
            <KpiCard
              index={1}
              title="Suspicious / Fraud Detected"
              value={analysis.flagged_count.toLocaleString()}
              numericValue={analysis.flagged_count}
              delta={`${((analysis.flagged_count / Math.max(analysis.row_count, 1)) * 100).toFixed(1)}% of dataset`}
              deltaTone={analysis.flagged_count > 0 ? "danger" : "safe"}
              icon={ShieldAlert}
              accentColor="text-red-600 dark:text-red-400"
            />
            <KpiCard
              index={2}
              title="Highest Risk Score / Amount"
              value={`${analysis.max_risk_score.toFixed(1)} / 100`}
              numericValue={analysis.max_risk_score}
              decimals={1}
              suffix=" / 100"
              delta={
                analysis.max_risk_amount > 0
                  ? `Max flagged amount: $${analysis.max_risk_amount.toLocaleString()}`
                  : "Non-monetary / unlabeled"
              }
              deltaTone="warn"
              icon={AlertTriangle}
              accentColor="text-amber-600 dark:text-amber-400"
            />
            <KpiCard
              index={3}
              title="Model Used"
              value={analysis.model_used.split(" (")[0]}
              delta={analysis.model_used}
              icon={Cpu}
              accentColor="text-indigo-600 dark:text-indigo-400"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="vf-card vf-card-interactive p-5">
              <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white mb-2">
                Risk Score Distribution Histogram (0–100)
              </h3>
              <div className="h-64 w-full" role="img" aria-label="Risk score distribution by row count">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={histogram}>
                    <XAxis dataKey="bin_label" tick={{ fontSize: 10 }} />
                    <YAxis allowDecimals={false} width={36} />
                    <Tooltip />
                    <Bar dataKey="count" name="Rows" isAnimationActive={false}>
                      {histogram.map((bin) => <Cell key={bin.bin_label} fill="var(--vf-accent)" />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="vf-card vf-card-interactive p-5">
              <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white mb-2">
                Top Global Feature Drivers (SHAP / Attribution)
              </h3>
              <div className="h-64 w-full" role="img" aria-label="Mean absolute feature contributions">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={globalDrivers} layout="vertical">
                    <XAxis type="number" />
                    <YAxis type="category" dataKey="label" width={120} tick={{ fontSize: 10 }} />
                    <Tooltip />
                    <Bar dataKey="mean_abs_shap" name="Mean absolute contribution" fill="var(--vf-accent)"
                      isAnimationActive={false} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="vf-card overflow-hidden">
            <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-3">
              <div className="relative flex-1 min-w-[220px]">
                <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search row ID, decision, or explanation..."
                  className="w-full vf-input pl-9"
                />
              </div>
              <AnimatedTabs
                layoutGroupId="upload-risk-filter"
                value={tierFilter}
                onChange={setTierFilter}
                options={[
                  { id: "ALL", label: "All Rows" },
                  { id: "HIGH", label: "High Risk Only" },
                  { id: "MEDIUM", label: "Medium Risk" },
                ]}
              />
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-100 dark:bg-white/5 text-slate-600 dark:text-slate-400 uppercase tracking-wider">
                  <tr>
                    <th className="px-5 py-3">Row ID</th>
                    <th className="px-4 py-3">Amount</th>
                    <th className="px-4 py-3">Risk Score</th>
                    <th className="px-4 py-3">Verdict</th>
                    <th className="px-4 py-3">Plain-English Reason</th>
                    <th className="px-5 py-3 text-right">SHAP</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {filteredRows.slice(0, 100).map((row) => (
                    <tr
                      key={row.row_index}
                      onClick={() => setSelectedRow(row)}
                      className="hover:bg-cyan-500/[0.06] cursor-pointer transition"
                    >
                      <td className="px-5 py-3 font-mono font-semibold text-slate-900 dark:text-white">
                        {row.row_identifier}
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-700 dark:text-slate-300">
                        {row.amount_value !== null ? `$${row.amount_value.toFixed(2)}` : "—"}
                      </td>
                      <td className="px-4 py-3 font-mono font-bold text-slate-900 dark:text-slate-100">
                        {row.risk_score.toFixed(1)}
                      </td>
                      <td className="px-4 py-3">
                        <span
                          className={`px-2.5 py-0.5 rounded-full text-[10px] font-semibold border ${
                            row.risk_tier === "HIGH"
                              ? "bg-red-500/12 text-red-700 dark:text-red-300 border-red-500/40"
                              : row.risk_tier === "MEDIUM"
                              ? "bg-amber-500/12 text-amber-700 dark:text-amber-300 border-amber-500/40"
                              : "bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border-emerald-500/40"
                          }`}
                        >
                          {row.decision}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-slate-600 dark:text-slate-300 max-w-md truncate">
                        {row.plain_english_explanation}
                      </td>
                      <td className="px-5 py-3 text-right">
                        <button className="inline-flex items-center gap-1 text-cyan-600 dark:text-cyan-400 font-semibold hover:underline">
                          <Eye className="h-3.5 w-3.5" />
                          Explain
                        </button>
                      </td>
                    </tr>
                  ))}
                  {!filteredRows.length && (
                    <tr>
                      <td colSpan={6} className="px-5 py-8 text-center text-slate-500 dark:text-slate-400">
                        No rows match the selected risk filter.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </motion.div>
      )}

      {/* Slide-Over Row Drawer */}
      <AnimatePresence>
        {selectedRow && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setSelectedRow(null)}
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
                  <h2 className="font-mono text-lg font-bold text-slate-900 dark:text-white">
                    {selectedRow.row_identifier} · Score {selectedRow.risk_score.toFixed(1)}/100
                  </h2>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Verdict:{" "}
                    <span className="text-cyan-600 dark:text-cyan-400 font-semibold">
                      {selectedRow.decision}
                    </span>
                  </p>
                </div>
                <button
                  onClick={() => setSelectedRow(null)}
                  className="p-2 rounded-lg text-slate-500 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-white/10"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>

              <div className="rounded-xl bg-cyan-500/10 border border-cyan-500/25 p-4 mb-5">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-700 dark:text-cyan-400 mb-1.5">
                  <BrainCircuit className="h-4 w-4" />
                  Row Explanation
                </div>
                <p className="text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
                  {selectedRow.plain_english_explanation}
                </p>
              </div>

              <div className="mb-6">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                  SHAP / Anomaly Feature Drivers
                </h3>
                <ShapBreakdownChart drivers={selectedRow.top_drivers} />
              </div>

              <div>
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                  <FileCode2 className="h-4 w-4" />
                  Original CSV Row Values
                </div>
                <pre className="rounded-xl bg-slate-900 dark:bg-[#070B14] border border-slate-800 p-4 text-xs font-mono text-emerald-300 overflow-x-auto">
                  {JSON.stringify(selectedRow.row_payload, null, 2)}
                </pre>
              </div>
            </motion.aside>
          </>
        )}
      </AnimatePresence>
    </div>
  );
};
