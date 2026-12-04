import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Database, Save, User, CheckCircle2, Palette } from "lucide-react";
import { fraudApi } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { AnimatedTabs } from "../components/common/AnimatedTabs";
import type { SystemSettingsResponse } from "../types/veriflow";

export const SettingsPage: React.FC = () => {
  const { user } = useAuth();
  const { theme, setTheme } = useTheme();
  const [settings, setSettings] = useState<SystemSettingsResponse | null>(null);
  const [med, setMed] = useState(40);
  const [high, setHigh] = useState(70);
  const [psiMod, setPsiMod] = useState(0.1);
  const [psiCrit, setPsiCrit] = useState(0.25);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const canEdit = user?.role === "Admin";

  useEffect(() => {
    fraudApi.getSettings().then((s) => {
      setSettings(s);
      setMed(s.medium_threshold);
      setHigh(s.high_threshold);
      setPsiMod(s.psi_moderate_threshold);
      setPsiCrit(s.psi_critical_threshold);
    });
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!canEdit) return;
    setSavedMsg(null);
    setSaveError(null);
    try {
    const updated = await fraudApi.updateSettings({
      medium_threshold: med,
      high_threshold: high,
      psi_moderate_threshold: psiMod,
      psi_critical_threshold: psiCrit,
    });
    setSettings(updated);
    setSavedMsg("Threshold policy saved.");
    } catch {
      setSaveError("The threshold policy could not be saved. Check the cutoff values and try again.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="vf-card p-6">
        <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          System & API Settings
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-0.5">
          Configure appearance, decision thresholds and database status.
        </p>
      </div>

      {savedMsg && (
        <div className="rounded-xl bg-emerald-500/12 border border-emerald-500/35 px-4 py-3 text-xs text-emerald-700 dark:text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4" />
          {savedMsg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 space-y-6">
          <div className="vf-card p-6 flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-cyan-500/15 border border-cyan-500/30 text-cyan-600 dark:text-cyan-400">
                <Palette className="h-5 w-5" />
              </div>
              <div>
                <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">
                  Interface Theme
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Switch smoothly between Obsidian Pulse (Dark) and Polar Glass (Light).
                </p>
              </div>
            </div>
            <AnimatedTabs
              layoutGroupId="settings-theme-tabs"
              value={theme}
              onChange={setTheme}
              options={[
                { id: "dark", label: "Obsidian Pulse (Dark)" },
                { id: "light", label: "Polar Glass (Light)" },
              ]}
            />
          </div>

          <form onSubmit={handleSave} className="vf-card p-6 space-y-5">
            {saveError && <p role="alert" className="text-sm text-red-700">{saveError}</p>}
            {!canEdit && <p className="text-sm">Only administrators can change global thresholds.</p>}
            <fieldset disabled={!canEdit} className="space-y-5">
            <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">
              Decision & Drift Thresholds
            </h2>

            <div className="space-y-4">
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-slate-700 dark:text-slate-300 font-medium">
                    REVIEW Cutoff (Medium Risk)
                  </span>
                  <span className="font-mono text-amber-600 dark:text-amber-400 font-bold">
                    {med} / 100
                  </span>
                </div>
                <input
                  type="range"
                  min={10}
                  max={Math.min(80, high - 5)}
                  value={med}
                  onChange={(e) => setMed(Number(e.target.value))}
                  className="w-full accent-amber-500"
                />
              </div>

              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-slate-700 dark:text-slate-300 font-medium">
                    BLOCK Cutoff (High Fraud Risk)
                  </span>
                  <span className="font-mono text-red-600 dark:text-red-400 font-bold">
                    {high} / 100
                  </span>
                </div>
                <input
                  type="range"
                  min={Math.max(20, med + 5)}
                  max={95}
                  value={high}
                  onChange={(e) => setHigh(Number(e.target.value))}
                  className="w-full accent-red-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-4 pt-2">
                <div>
                  <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1">
                    Moderate PSI Alert
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    min={0.02}
                    max={0.4}
                    value={psiMod}
                    onChange={(e) => setPsiMod(Number(e.target.value))}
                    className="w-full vf-input font-mono"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1">
                    Critical PSI Drift Alert
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    min={0.1}
                    max={0.9}
                    value={psiCrit}
                    onChange={(e) => setPsiCrit(Number(e.target.value))}
                    className="w-full vf-input font-mono"
                  />
                </div>
              </div>
            </div>

            <motion.button
              whileTap={{ scale: 0.98 }}
              type="submit"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-600 to-indigo-600 hover:from-cyan-500 hover:to-indigo-500 text-white text-sm font-semibold shadow-lg shadow-cyan-600/20 transition"
            >
              <Save className="h-4 w-4" />
              Save Threshold Policy
            </motion.button>
            </fieldset>
          </form>
        </div>

        <div className="lg:col-span-5 space-y-6">
          <div className="vf-card p-6 space-y-3">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
              <Database className="h-4 w-4 text-emerald-500" />
              Database Connection Status
            </div>
            <div className="flex items-center justify-between rounded-xl bg-slate-100 dark:bg-white/5 border border-slate-200 dark:border-white/10 p-3">
              <span className="text-xs text-slate-500 dark:text-slate-400">Active Engine</span>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-mono font-semibold bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/35 uppercase">
                {settings?.database_backend ?? "connecting..."}
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              The application uses the database configured by the operator.
            </p>
          </div>

          {user && (
            <div className="vf-card p-6 space-y-3">
              <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                <User className="h-4 w-4 text-cyan-500" />
                Account profile
              </div>
              <div className="text-xs space-y-1.5 text-slate-700 dark:text-slate-300">
                <div>
                  <span className="text-slate-500">Name:</span> {user.full_name}
                </div>
                <div>
                  <span className="text-slate-500">Email:</span> {user.email}
                </div>
                <div>
                  <span className="text-slate-500">Role:</span>{" "}
                  <span className="text-cyan-600 dark:text-cyan-400 font-semibold">{user.role}</span>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
