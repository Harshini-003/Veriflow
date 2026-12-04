import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { RefreshCw, AlertTriangle, CheckCircle2, Activity } from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { fraudApi } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import type { DriftStatusResponse } from "../types/veriflow";
import { KpiCard } from "../components/common/KpiCard";
import { AnimatedTabs } from "../components/common/AnimatedTabs";

export const MonitoringPage: React.FC = () => {
  const { user } = useAuth();
  const canRetrain = user?.role === "Admin";
  const [error, setError] = useState<string | null>(null);
  const { isDark } = useTheme();
  const [shiftMode, setShiftMode] = useState<"none" | "moderate" | "severe">("none");
  const [drift, setDrift] = useState<DriftStatusResponse | null>(null);
  const [selectedFeature, setSelectedFeature] = useState<string>("amount");
  const [retraining, setRetraining] = useState(false);
  const [retrainMsg, setRetrainMsg] = useState<string | null>(null);

  const fetchDrift = async (mode: "none" | "moderate" | "severe") => {
    const res = await fraudApi.getDrift(mode);
    setDrift(res);
    if (res.features.length && !res.features.some((f) => f.feature === selectedFeature)) {
      setSelectedFeature(res.features[0].feature);
    }
  };

  useEffect(() => {
    setError(null);
    fetchDrift(shiftMode).catch(() => setError("Could not load drift measurements."));
  }, [shiftMode]);

  const handleRetrain = async () => {
    if (!canRetrain) return;
    setRetraining(true);
    setRetrainMsg(null);
    try {
      const res = await fraudApi.triggerRetrain(`monitoring_${shiftMode}_drift`);
      setRetrainMsg(
        `Retraining complete: ${res.champion_model} (${res.new_version}), average precision ${res.metrics.pr_auc.toFixed(4)}.`
      );
      await fetchDrift(shiftMode);
    } catch {
      setError("Retraining could not be completed.");
    } finally {
      setRetraining(false);
    }
  };

  const activeFeature = drift?.features.find((f) => f.feature === selectedFeature) || drift?.features[0];
  const chartData = activeFeature
    ? activeFeature.bin_labels.map((label, idx) => ({
        bin: label,
        Baseline: activeFeature.baseline_pct[idx],
        Current: activeFeature.current_pct[idx],
      }))
    : [];

  const axisColor = isDark ? "#94A3B8" : "#475569";
  const gridColor = isDark ? "rgba(148,163,184,0.12)" : "rgba(15,23,42,0.08)";

  return (
    <div className="space-y-6">
      <div className="vf-card p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Data Drift & MLOps Health
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400 mt-0.5">
            Population Stability Index (PSI) & Kolmogorov–Smirnov covariate monitoring against training baseline.
          </p>
        </div>
        <motion.button
          whileTap={{ scale: 0.97 }}
          onClick={handleRetrain}
          disabled={retraining || !canRetrain}
          title={canRetrain ? undefined : "Admin role required"}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-cyan-600 to-indigo-600 hover:from-cyan-500 hover:to-indigo-500 text-white text-sm font-semibold shadow-lg shadow-cyan-600/20 transition"
        >
          <RefreshCw className={`h-4 w-4 ${retraining ? "animate-spin" : ""}`} />
          {retraining ? "Running Retraining Pipeline..." : "Trigger Retraining Pipeline"}
        </motion.button>
      </div>

      {error && <p role="alert" className="vf-card p-4 text-sm text-red-700">{error}</p>}
      {retrainMsg && (
        <div className="rounded-xl bg-emerald-500/12 border border-emerald-500/35 px-4 py-3 text-xs text-emerald-700 dark:text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4" />
          {retrainMsg}
        </div>
      )}

      <div className="vf-card p-4 flex flex-wrap items-center justify-between gap-3">
        <span className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          Live Traffic Distribution Mode
        </span>
        <AnimatedTabs
          layoutGroupId="drift-shift-tabs"
          value={shiftMode}
          onChange={setShiftMode}
          options={[
            { id: "none", label: "Baseline Traffic (Stable)" },
            { id: "moderate", label: "Moderate Shift (+25%)" },
            { id: "severe", label: "Severe Drift (+85%)" },
          ]}
        />
      </div>

      {drift && (
        <>
          {drift.drift_detected && (
            <motion.div
              initial={{ opacity: 0, scale: 0.99 }}
              animate={{ opacity: 1, scale: 1 }}
              className="rounded-xl bg-red-500/12 border border-red-500/40 px-5 py-4 flex items-center gap-3"
            >
              <AlertTriangle className="h-5 w-5 text-red-500 shrink-0 animate-pulse" />
              <div>
                <div className="text-sm font-semibold text-red-700 dark:text-red-300">
                  Critical Covariate Drift Alert — {drift.max_psi_feature} (PSI {drift.max_psi.toFixed(4)})
                </div>
                <div className="text-xs text-red-600 dark:text-red-200/80">
                  Distribution exceeded critical PSI threshold ({drift.thresholds.critical_psi}). Retraining recommended.
                </div>
              </div>
            </motion.div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <KpiCard
              index={0}
              title="Drift Health Status"
              value={drift.status_level}
              delta={`Critical PSI >= ${drift.thresholds.critical_psi}`}
              deltaTone={drift.status_level === "STABLE" ? "safe" : drift.status_level === "MODERATE" ? "warn" : "danger"}
              icon={Activity}
            />
            <KpiCard
              index={1}
              title="Max Feature PSI"
              value={drift.max_psi.toFixed(4)}
              numericValue={drift.max_psi}
              decimals={4}
              delta={`Feature: ${drift.max_psi_feature}`}
              deltaTone={drift.drift_detected ? "danger" : "neutral"}
              icon={AlertTriangle}
            />
            <KpiCard
              index={2}
              title="Mean Portfolio PSI"
              value={drift.overall_psi.toFixed(4)}
              numericValue={drift.overall_psi}
              decimals={4}
              delta={`Sample n=${drift.sample_size} vs ref n=${drift.reference_size}`}
              deltaTone="neutral"
              icon={CheckCircle2}
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 vf-card vf-card-interactive p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white">
                  Training Baseline vs. Live Traffic Distribution
                </h3>
                <select
                  className="vf-input text-xs py-1.5"
                  value={selectedFeature}
                  onChange={(e) => setSelectedFeature(e.target.value)}
                >
                  {drift.features.map((f) => (
                    <option key={f.feature} value={f.feature}>
                      {f.label} (PSI {f.psi.toFixed(3)})
                    </option>
                  ))}
                </select>
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid stroke={gridColor} />
                    <XAxis dataKey="bin" stroke={axisColor} tick={{ fontSize: 10, fill: axisColor }} />
                    <YAxis stroke={axisColor} tick={{ fontSize: 11, fill: axisColor }} unit="%" />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: isDark ? "#0B1220" : "#FFFFFF",
                        border: `1px solid ${isDark ? "rgba(148,163,184,0.25)" : "#E2E8F0"}`,
                        borderRadius: "10px",
                        fontSize: "12px",
                        color: isDark ? "#F8FAFC" : "#0F172A",
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: "12px" }} />
                    <Bar dataKey="Baseline" fill="#06B6D4" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                    <Bar
                      dataKey="Current"
                      fill={activeFeature?.status === "CRITICAL" ? "#EF4444" : "#10B981"}
                      radius={[4, 4, 0, 0]}
                      isAnimationActive={false}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="lg:col-span-5 vf-card vf-card-interactive p-5 overflow-x-auto">
              <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white mb-3">
                Feature PSI & KS-Test Telemetry
              </h3>
              <table className="w-full text-left text-xs">
                <thead className="text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="py-2 pr-2">Feature</th>
                    <th className="py-2 pr-2">PSI</th>
                    <th className="py-2 pr-2">KS p-val</th>
                    <th className="py-2">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {drift.features.map((f) => (
                    <tr key={f.feature} className="hover:bg-slate-50 dark:hover:bg-white/[0.03]">
                      <td className="py-2.5 pr-2 text-slate-800 dark:text-slate-200">{f.label}</td>
                      <td className="py-2.5 pr-2 font-mono text-slate-900 dark:text-slate-100">{f.psi.toFixed(4)}</td>
                      <td className="py-2.5 pr-2 font-mono text-slate-500 dark:text-slate-400">
                        {f.ks_pvalue.toFixed(4)}
                      </td>
                      <td className="py-2.5">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${
                            f.status === "CRITICAL"
                              ? "bg-red-500/12 text-red-700 dark:text-red-300 border-red-500/40"
                              : f.status === "MODERATE"
                              ? "bg-amber-500/12 text-amber-700 dark:text-amber-300 border-amber-500/40"
                              : "bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border-emerald-500/40"
                          }`}
                        >
                          {f.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
