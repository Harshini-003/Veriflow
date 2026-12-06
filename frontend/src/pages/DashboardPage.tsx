import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Activity, DollarSign, ShieldCheck, Cpu, Zap, BrainCircuit } from "lucide-react";
import { fraudApi } from "../services/api";
import type { DashboardKPIs, PredictionResult, TransactionPayload } from "../types/veriflow";
import { KpiCard } from "../components/common/KpiCard";
import { DecisionBadge } from "../components/common/DecisionBadge";
import { RiskGauge } from "../components/charts/RiskGauge";
import { ShapBreakdownChart } from "../components/charts/ShapBreakdownChart";
import { AnimatedTabs } from "../components/common/AnimatedTabs";

const PRESETS: Record<string, TransactionPayload> = {
  "Normal Retail Purchase": {
    transaction_id: "TXN-RETAIL-1042",
    amount: 58.4,
    merchant_category: "grocery",
    device_type: "pos_terminal",
    card_present: 1,
    country_mismatch: 0,
    hour_of_day: 14,
    is_weekend: 0,
    tx_count_1h: 1,
    tx_count_24h: 2,
    distance_from_home_km: 2.5,
    account_age_days: 1450,
  },
  "High-Value Cross-Border Anomaly": {
    transaction_id: "TXN-XBRD-8821",
    amount: 4650.0,
    merchant_category: "electronics",
    device_type: "web_desktop",
    card_present: 0,
    country_mismatch: 1,
    hour_of_day: 2,
    is_weekend: 1,
    tx_count_1h: 4,
    tx_count_24h: 7,
    distance_from_home_km: 2350.0,
    account_age_days: 95,
  },
  "Rapid Velocity Card Testing": {
    transaction_id: "TXN-VEL-9934",
    amount: 890.0,
    merchant_category: "crypto_exchange",
    device_type: "emulator",
    card_present: 0,
    country_mismatch: 1,
    hour_of_day: 3,
    is_weekend: 0,
    tx_count_1h: 17,
    tx_count_24h: 31,
    distance_from_home_km: 740.0,
    account_age_days: 11,
  },
};

export const DashboardPage: React.FC = () => {
  const [kpis, setKpis] = useState<DashboardKPIs | null>(null);
  const [selectedPreset, setSelectedPreset] = useState<string>("Normal Retail Purchase");
  const [form, setForm] = useState<TransactionPayload>(PRESETS["Normal Retail Purchase"]);
  const [result, setResult] = useState<PredictionResult | null>(null);
  const [scoring, setScoring] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadKpis = async () => {
    const res = await fraudApi.getTransactions({ limit: 5 });
    setKpis(res.kpis);
  };

  useEffect(() => {
    loadKpis().catch(() => setError("Transaction metrics could not be loaded."));
  }, []);

  const runScoring = async (payload: TransactionPayload) => {
    setScoring(true);
    setError(null);
    try {
      const res = await fraudApi.predict(payload);
      setResult(res);
      await loadKpis();
    } catch {
      setError("The transaction could not be scored or the ledger could not be refreshed.");
    } finally {
      setScoring(false);
    }
  };

  const applyPreset = (name: string) => {
    setSelectedPreset(name);
    const next = { ...PRESETS[name], transaction_id: `TXN-${crypto.randomUUID()}` };
    setForm(next);
    setResult(null);
  };

  return (
    <div className="space-y-6">
      <div className="vf-card p-6 relative overflow-hidden">
        <div className="pointer-events-none absolute -right-14 -top-14 h-44 w-44 rounded-full bg-gradient-to-br from-cyan-500/20 to-indigo-500/20 blur-3xl" />
        <h1 className="font-display text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          Executive Command Center
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
          Score transactions for analyst review and inspect the signals behind the result.
        </p>
      </div>
      {error && <p role="alert" className="vf-card p-4 text-sm text-red-700">{error}</p>}

      {/* Bento KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KpiCard
          index={0}
          title="Transactions Scanned"
          value={kpis ? kpis.total_scanned.toLocaleString() : "—"}
          numericValue={kpis?.total_scanned}
          delta={kpis ? `${kpis.review_count} flagged for review` : "Loading..."}
          deltaTone="neutral"
          icon={Activity}
        />
        <KpiCard
          index={1}
          title="Flagged Amount ($)"
          value={kpis ? `$${kpis.flagged_amount_usd.toLocaleString()}` : "—"}
          numericValue={kpis?.flagged_amount_usd}
          decimals={2}
          prefix="$"
          delta={kpis ? `${kpis.fraud_blocked} blocked (${kpis.block_rate_pct}%)` : "Loading..."}
          deltaTone="danger"
          icon={DollarSign}
          accentColor="text-emerald-600 dark:text-emerald-400"
        />
        <KpiCard
          index={2}
          title="Model evaluation · Precision / Recall"
          value={kpis?.precision != null && kpis.recall != null ? `${(kpis.precision * 100).toFixed(1)}% / ${(kpis.recall * 100).toFixed(1)}%` : "Unavailable"}
          delta={kpis?.average_scoring_ms != null ? `Mean scoring: ${kpis.average_scoring_ms} ms` : "Synthetic benchmark"}
          deltaTone="safe"
          icon={ShieldCheck}
          accentColor="text-emerald-600 dark:text-emerald-400"
        />
        <KpiCard
          index={3}
          title="Active Production Model"
          value={kpis ? kpis.active_version : "—"}
          delta={kpis ? kpis.active_model : "Loading..."}
          deltaTone="neutral"
          icon={Cpu}
          accentColor="text-indigo-600 dark:text-indigo-400"
        />
      </div>

      {/* Main Bento Split: Simulator & XAI Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 vf-card vf-card-interactive p-6 space-y-5">
          <div>
            <h2 className="font-display text-base font-bold text-slate-900 dark:text-white">
              Real-Time Transaction Risk Simulator
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Select a preset scenario or customize features below.
            </p>
          </div>

          <AnimatedTabs
            layoutGroupId="dashboard-presets"
            value={selectedPreset}
            onChange={applyPreset}
            options={Object.keys(PRESETS).map((name) => ({ id: name, label: name }))}
          />

          <form
            onSubmit={(e) => {
              e.preventDefault();
              runScoring(form);
            }}
            className="space-y-3.5"
          >
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[11px] font-semibold text-slate-600 dark:text-slate-400 mb-1">
                  Transaction ID
                </label>
                <input
                  className="w-full vf-input font-mono text-xs"
                  value={form.transaction_id}
                  onChange={(e) => setForm({ ...form, transaction_id: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-600 dark:text-slate-400 mb-1">
                  Amount ($)
                </label>
                <input
                  type="number"
                  min={0.01}
                  max={1000000}
                  step="0.01"
                  className="w-full vf-input font-mono"
                  value={form.amount}
                  onChange={(e) => setForm({ ...form, amount: Number(e.target.value) })}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[11px] font-semibold text-slate-600 dark:text-slate-400 mb-1">
                  Merchant Category
                </label>
                <select
                  className="w-full vf-input"
                  value={form.merchant_category}
                  onChange={(e) =>
                    setForm({ ...form, merchant_category: e.target.value as TransactionPayload["merchant_category"] })
                  }
                >
                  {["grocery", "retail", "dining", "travel", "electronics", "crypto_exchange", "digital_goods", "utilities"].map(
                    (c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    )
                  )}
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-600 dark:text-slate-400 mb-1">
                  Device Type
                </label>
                <select
                  className="w-full vf-input"
                  value={form.device_type}
                  onChange={(e) =>
                    setForm({ ...form, device_type: e.target.value as TransactionPayload["device_type"] })
                  }
                >
                  {["mobile_ios", "mobile_android", "web_desktop", "pos_terminal", "emulator"].map((d) => (
                    <option key={d} value={d}>
                      {d}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="block text-[11px] font-semibold text-slate-600 dark:text-slate-400 mb-1">
                  Hour (UTC)
                </label>
                <input
                  type="number"
                  min={0}
                  max={23}
                  className="w-full vf-input font-mono"
                  value={form.hour_of_day}
                  onChange={(e) => setForm({ ...form, hour_of_day: Number(e.target.value) })}
                />
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-600 dark:text-slate-400 mb-1">
                  1h Velocity
                </label>
                <input
                  type="number"
                  min={1}
                  className="w-full vf-input font-mono"
                  value={form.tx_count_1h}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      tx_count_1h: Number(e.target.value),
                      tx_count_24h: Math.max(form.tx_count_24h, Number(e.target.value)),
                    })
                  }
                />
              </div>
              <div>
                <label className="block text-[11px] font-semibold text-slate-600 dark:text-slate-400 mb-1">
                  Distance (km)
                </label>
                <input
                  type="number"
                  min={0}
                  max={25000}
                  step="any"
                  className="w-full vf-input font-mono"
                  value={form.distance_from_home_km}
                  onChange={(e) => setForm({ ...form, distance_from_home_km: Number(e.target.value) })}
                />
              </div>
            </div>

            <div className="grid grid-cols-3 gap-2 pt-1 text-xs">
              <label className="flex items-center gap-2 text-slate-700 dark:text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={Boolean(form.card_present)}
                  onChange={(e) => setForm({ ...form, card_present: e.target.checked ? 1 : 0 })}
                />
                Card Present
              </label>
              <label className="flex items-center gap-2 text-slate-700 dark:text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={Boolean(form.country_mismatch)}
                  onChange={(e) => setForm({ ...form, country_mismatch: e.target.checked ? 1 : 0 })}
                />
                Geo Mismatch
              </label>
              <label className="flex items-center gap-2 text-slate-700 dark:text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={Boolean(form.is_weekend)}
                  onChange={(e) => setForm({ ...form, is_weekend: e.target.checked ? 1 : 0 })}
                />
                Weekend
              </label>
            </div>

            <motion.button
              whileTap={{ scale: 0.98 }}
              type="submit"
              disabled={scoring}
              className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-cyan-600 to-indigo-600 hover:from-cyan-500 hover:to-indigo-500 text-white font-semibold text-sm shadow-lg shadow-cyan-600/20 transition"
            >
              <Zap className="h-4 w-4" />
              {scoring ? "Scoring Transaction..." : "Score Transaction Live"}
            </motion.button>
          </form>
        </div>

        {/* Verdict & SHAP Panel */}
        <div className="lg:col-span-7 vf-card vf-card-interactive p-6 space-y-5">
          {result ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 dark:border-slate-800 pb-4">
                <div>
                  <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Authorization Decision
                  </div>
                  <div className="font-mono text-lg font-bold text-slate-900 dark:text-white mt-0.5">
                    {result.transaction_id} ·{" "}
                    <span className="text-xs text-slate-500 dark:text-slate-400">
                      {result.model_name} ({result.model_version})
                    </span>
                  </div>
                </div>
                <DecisionBadge decision={result.decision} />
              </div>

              <RiskGauge
                score={result.risk_score}
                probability={result.fraud_probability}
                scoreKind={result.score_kind}
                decision={result.decision}
              />

              <div className="rounded-xl bg-cyan-500/10 border border-cyan-500/25 p-4">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-700 dark:text-cyan-400 mb-1">
                  <BrainCircuit className="h-4 w-4" />
                  Plain-English Analyst Reasoning
                </div>
                <p className="text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
                  {result.plain_english_explanation}
                </p>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                  SHAP Top Positive (Red) & Mitigating (Green) Drivers
                </h3>
                <ShapBreakdownChart drivers={result.top_drivers} />
              </div>
            </>
          ) : (
            <div className="h-full flex items-center justify-center text-sm text-slate-500 dark:text-slate-400">
              Scoring initial transaction...
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
