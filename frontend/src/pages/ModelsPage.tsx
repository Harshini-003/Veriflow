import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Trophy, Rocket, Lock, CheckCircle2 } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import { fraudApi } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import type { ModelsArenaResponse } from "../types/veriflow";
import { ArenaCurves } from "../components/charts/ArenaCurves";

export const ModelsPage: React.FC = () => {
  const { user } = useAuth();
  const { isDark } = useTheme();
  const [arena, setArena] = useState<ModelsArenaResponse | null>(null);
  const [promoting, setPromoting] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadArena = async () => {
    const data = await fraudApi.getModels();
    setArena(data);
  };

  useEffect(() => {
    loadArena().catch(() => setNotice("The model arena could not be loaded."));
  }, []);

  const handlePromote = async (modelKey: string) => {
    setPromoting(modelKey);
    setNotice(null);
    try {
      const updated = await fraudApi.promoteModel(modelKey);
      setArena(updated);
      setNotice(`Promoted ${updated.champion_name} (${updated.champion_version}) to live production.`);
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setNotice(msg || "Promotion requires Admin role.");
    } finally {
      setPromoting(null);
    }
  };

  const rollback = async () => {
    setPromoting("rollback");
    try {
      const updated = await fraudApi.rollbackModel();
      setArena(updated);
      setNotice(`Restored ${updated.champion_name} (${updated.champion_version}).`);
    } catch {
      setNotice("The previous model could not be restored.");
    } finally {
      setPromoting(null);
    }
  };

  const isAdmin = user?.role === "Admin";
  const axisColor = isDark ? "#94A3B8" : "#475569";
  const labelColor = isDark ? "#E2E8F0" : "#1E293B";
  const gridColor = isDark ? "rgba(148,163,184,0.12)" : "rgba(15,23,42,0.08)";

  return (
    <div className="space-y-6">
      <div className="vf-card p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Model Arena & MLflow Experiments
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400 mt-0.5">
            Stratified CV + SMOTE benchmark across Logistic Regression, Random Forest, XGBoost, and Isolation Forest.
          </p>
        </div>
        {arena?.can_rollback && isAdmin && <button type="button" className="vf-primary text-sm" disabled={promoting !== null} onClick={rollback}>Restore previous model</button>}
        {arena && (
          <div className="flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-500/12 border border-emerald-500/35 text-emerald-700 dark:text-emerald-300 text-xs font-semibold">
            <Trophy className="h-4 w-4" />
            Active Production: {arena.champion_name} ({arena.champion_version})
          </div>
        )}
      </div>

      {notice && (
        <div className="rounded-xl bg-cyan-500/12 border border-cyan-500/35 px-4 py-3 text-xs text-cyan-800 dark:text-cyan-200 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 text-cyan-500" />
          {notice}
        </div>
      )}

      {arena && (
        <>
          <div className="vf-card overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <h2 className="font-display text-sm font-bold text-slate-900 dark:text-white">
                MLflow Candidate Benchmark
              </h2>
              {!isAdmin && (
                <span className="inline-flex items-center gap-1.5 text-[11px] text-amber-600 dark:text-amber-400 font-medium">
                  <Lock className="h-3.5 w-3.5" />
                  Admin role required to promote models
                </span>
              )}
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-100 dark:bg-white/5 text-slate-600 dark:text-slate-400 uppercase tracking-wider">
                  <tr>
                    <th className="px-5 py-3">Model</th>
                    <th className="px-4 py-3">PR-AUC</th>
                    <th className="px-4 py-3">ROC-AUC</th>
                    <th className="px-4 py-3">F1</th>
                    <th className="px-4 py-3">Precision</th>
                    <th className="px-4 py-3">Recall</th>
                    <th className="px-4 py-3">Train (s)</th>
                    <th className="px-5 py-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {arena.arena_models.map((m) => {
                    const active = m.model_key === arena.champion_key;
                    return (
                      <tr key={m.model_key} className="hover:bg-slate-50 dark:hover:bg-white/[0.03] transition">
                        <td className="px-5 py-3.5 font-semibold text-slate-900 dark:text-white">
                          <div className="flex items-center gap-2">
                            {m.display_name}
                            {active && (
                              <span className="px-2 py-0.5 rounded-full text-[10px] bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/35">
                                PRODUCTION
                              </span>
                            )}
                          </div>
                        </td>
                        <td className="px-4 py-3.5 font-mono text-emerald-600 dark:text-emerald-400 font-semibold">
                          {m.pr_auc.toFixed(4)}
                        </td>
                        <td className="px-4 py-3.5 font-mono text-slate-700 dark:text-slate-200">{m.roc_auc.toFixed(4)}</td>
                        <td className="px-4 py-3.5 font-mono text-slate-700 dark:text-slate-200">{m.f1.toFixed(4)}</td>
                        <td className="px-4 py-3.5 font-mono text-slate-700 dark:text-slate-200">{m.precision.toFixed(4)}</td>
                        <td className="px-4 py-3.5 font-mono text-slate-700 dark:text-slate-200">{m.recall.toFixed(4)}</td>
                        <td className="px-4 py-3.5 font-mono text-slate-500 dark:text-slate-400">
                          {m.train_seconds.toFixed(2)}s
                        </td>
                        <td className="px-5 py-3.5 text-right">
                          {active ? (
                            <span className="text-[11px] text-slate-400 font-medium">Active Champion</span>
                          ) : (
                            <motion.button
                              whileTap={{ scale: 0.96 }}
                              disabled={!isAdmin || promoting === m.model_key}
                              onClick={() => handlePromote(m.model_key)}
                              title={isAdmin ? "Promote model to production" : "Admin role required"}
                              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                                isAdmin
                                  ? "bg-gradient-to-r from-cyan-600 to-indigo-600 hover:from-cyan-500 hover:to-indigo-500 text-white"
                                  : "bg-slate-100 dark:bg-white/5 text-slate-400 border border-slate-200 dark:border-white/10 cursor-not-allowed"
                              }`}
                            >
                              <Rocket className="h-3.5 w-3.5" />
                              {promoting === m.model_key ? "Promoting..." : "Promote to Production"}
                            </motion.button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          <ArenaCurves models={arena.arena_models} />

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="vf-card vf-card-interactive p-5">
              <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white mb-3">
                Global SHAP Feature Importance
              </h3>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={arena.global_shap.slice(0, 8)}
                    layout="vertical"
                    margin={{ top: 4, right: 20, left: 10, bottom: 4 }}
                  >
                    <CartesianGrid stroke={gridColor} horizontal={false} />
                    <XAxis type="number" stroke={axisColor} tick={{ fontSize: 11, fill: axisColor }} />
                    <YAxis type="category" dataKey="label" width={175} tick={{ fontSize: 11, fill: labelColor }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: isDark ? "#0B1220" : "#FFFFFF",
                        border: `1px solid ${isDark ? "rgba(148,163,184,0.25)" : "#E2E8F0"}`,
                        borderRadius: "10px",
                        fontSize: "12px",
                        color: isDark ? "#F8FAFC" : "#0F172A",
                      }}
                    />
                    <Bar dataKey="mean_abs_shap" fill="#06B6D4" radius={[4, 4, 4, 4]} isAnimationActive={false} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="vf-card vf-card-interactive p-5 overflow-x-auto">
              <h3 className="font-display text-sm font-bold text-slate-900 dark:text-white mb-3">
                Production Promotion Audit Trail
              </h3>
              <table className="w-full text-left text-xs">
                <thead className="text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="py-2 pr-3">Version</th>
                    <th className="py-2 pr-3">Model</th>
                    <th className="py-2 pr-3">PR-AUC</th>
                    <th className="py-2">Promoted By</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {arena.version_history.map((v) => (
                    <tr key={v.id}>
                      <td className="py-2.5 pr-3 font-mono text-cyan-600 dark:text-cyan-400 font-semibold">
                        {v.version}
                      </td>
                      <td className="py-2.5 pr-3 text-slate-800 dark:text-slate-200">{v.display_name}</td>
                      <td className="py-2.5 pr-3 font-mono text-emerald-600 dark:text-emerald-400">
                        {v.pr_auc.toFixed(4)}
                      </td>
                      <td className="py-2.5 text-slate-500 dark:text-slate-400">{v.promoted_by}</td>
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
