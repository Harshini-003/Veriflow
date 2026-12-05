import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, ArrowRight, FileSpreadsheet, ScanSearch, ShieldCheck } from "lucide-react";
import { Brand } from "../components/common/Brand";
import { DecisionBadge } from "../components/common/DecisionBadge";
import { RiskGauge } from "../components/charts/RiskGauge";
import { fraudApi } from "../services/api";
import type { PredictionResult, TransactionPayload } from "../types/veriflow";
import type { PortfolioScore } from "../services/portfolio";

const portfolio = import.meta.env.MODE === "portfolio";

const scenarios: { label: string; payload: TransactionPayload }[] = [
  { label: "Local purchase", payload: { transaction_id: "SAMPLE-101", amount: 54.9, merchant_category: "grocery", device_type: "pos_terminal", card_present: 1, country_mismatch: 0, hour_of_day: 15, is_weekend: 0, tx_count_1h: 1, tx_count_24h: 2, distance_from_home_km: 3.1, account_age_days: 1520 } },
  { label: "Overnight purchase abroad", payload: { transaction_id: "SAMPLE-908", amount: 4780, merchant_category: "electronics", device_type: "web_desktop", card_present: 0, country_mismatch: 1, hour_of_day: 2, is_weekend: 1, tx_count_1h: 5, tx_count_24h: 9, distance_from_home_km: 2450, account_age_days: 42 } },
];

const capabilities = [
  { title: "Transaction intelligence", text: "Score individual transactions and inspect the signals behind each risk assessment.", icon: ScanSearch },
  { title: "Dataset Studio", text: "Inspect CSV schemas, analyze transaction batches and export results for review.", icon: FileSpreadsheet },
  { title: "Model operations", text: "Compare benchmark models, review feature drift and govern model changes.", icon: Activity },
];

export function LandingPage() {
  const [scenarioIndex, setScenarioIndex] = useState(1);
  const [preview, setPreview] = useState<Pick<PredictionResult, "risk_score" | "fraud_probability" | "decision" | "plain_english_explanation"> | PortfolioScore | null>(null);
  const [failed, setFailed] = useState(false);
  const scenario = scenarios[scenarioIndex];

  useEffect(() => {
    let current = true;
    const scoring = portfolio
      ? import("../services/portfolio").then(({ scorePortfolioSample }) => scorePortfolioSample(scenario.payload))
      : fraudApi.preview(scenario.payload);
    scoring
      .then((result) => { if (current) setPreview(result); })
      .catch(() => { if (current) setFailed(true); });
    return () => { current = false; };
  }, [scenario]);

  return (
    <div className="min-h-screen">
      <header className="border-b border-[var(--vf-border)] bg-[var(--vf-sidebar)]">
        <nav aria-label="Main" className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 py-4 sm:px-10">
          <Link to="/" aria-label="Veriflow home"><Brand /></Link>
          <div className="flex items-center gap-4 text-sm font-semibold sm:gap-8">
            <a className="hidden sm:inline" href="#platform">Platform</a>
            <a className="hidden md:inline" href="#governance">Governance</a>
            {!portfolio && <><Link to="/login">Sign in</Link><Link to="/signup" className="vf-primary">Create account</Link></>}
          </div>
        </nav>
      </header>

      <main className="mx-auto max-w-7xl px-5 sm:px-10">
        <section className="grid items-center gap-10 py-14 lg:grid-cols-[1fr_0.95fr] lg:gap-16 lg:py-24">
          <div>
            <p className="mb-5 text-sm font-semibold text-[var(--vf-accent)]">Explainable fraud detection</p>
            <h1 className="font-display text-5xl font-bold leading-[1.04] tracking-tight sm:text-6xl xl:text-7xl">Intelligence<br />Beyond Risk.</h1>
            <p className="mt-6 max-w-xl text-lg leading-8 text-[var(--vf-text-muted)]">Assess suspicious transactions, understand what drove the score, and oversee the models behind your decisions.</p>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              {!portfolio && <Link to="/login" className="vf-primary">Open workspace <ArrowRight aria-hidden="true" size={17} /></Link>}
              <a href="#preview" className="rounded-lg border border-[var(--vf-border)] bg-[var(--vf-surface)] px-4 py-2.5 text-sm font-semibold">Explore the preview</a>
            </div>
            {portfolio && <p className="mt-5 text-sm leading-6 text-[var(--vf-text-muted)]">This portfolio demo runs a trained logistic model in your browser on two synthetic samples. Accounts, CSV, investigations, and model governance require the full local application.</p>}
          </div>

          <section id="preview" aria-labelledby="preview-heading" className="vf-card min-w-0 p-5 sm:p-7">
            <p className="text-sm font-semibold text-[var(--vf-accent)]">Synthetic transaction samples</p>
            <h2 id="preview-heading" className="mt-1 font-display text-2xl font-bold">{portfolio ? "Browser inference preview" : "Live transaction preview"}</h2>
            <div className="mt-4 flex flex-wrap gap-2" aria-label="Transaction samples">
              {scenarios.map(({ label }, index) => (
                <button key={label} type="button" aria-pressed={scenarioIndex === index}
                  className={scenarioIndex === index ? "vf-primary text-sm" : "rounded-lg border border-[var(--vf-border)] px-3 py-2 text-sm"}
                  onClick={() => { if (scenarioIndex !== index) { setPreview(null); setFailed(false); setScenarioIndex(index); } }}>
                  {label}
                </button>
              ))}
            </div>
            <div aria-live="polite" className="mt-5 flex min-h-52 items-center justify-center rounded-xl bg-[var(--vf-surface-muted)] p-4">
              {preview ? (
                <div className="w-full space-y-3">
                  <RiskGauge score={preview.risk_score} probability={preview.fraud_probability} decision={preview.decision} />
                  <DecisionBadge decision={preview.decision} />
                  <p className="text-sm leading-6 text-[var(--vf-text-muted)]">{preview.plain_english_explanation}</p>
                  {"contributions" in preview && <ul className="space-y-1 text-sm">
                    {preview.contributions.map(({ label, value }) => (
                      <li key={label} className="flex justify-between gap-3">
                        <span>{label}</span><span className="font-mono">{value > 0 ? "+" : ""}{value.toFixed(3)}</span>
                      </li>
                    ))}
                  </ul>}
                </div>
              ) : <p className="text-sm text-[var(--vf-text-muted)]">{failed ? "Live scoring is unavailable." : "Scoring the selected sample…"}</p>}
            </div>
          </section>
        </section>

        <section id="platform" className="border-t border-[var(--vf-border)] py-12" aria-labelledby="platform-heading">
          <h2 id="platform-heading" className="font-display text-3xl font-bold">The risk workspace</h2>
          <div className="mt-6 grid gap-4 md:grid-cols-3">
            {capabilities.map(({ title, text, icon: Icon }) => (
              <div key={title} className="vf-card vf-card-interactive p-6">
                <Icon aria-hidden="true" className="h-5 w-5 text-[var(--vf-accent)]" />
                <h3 className="mt-4 text-lg font-bold">{title}</h3>
                <p className="mt-2 text-sm leading-6 text-[var(--vf-text-muted)]">{text}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="governance" aria-labelledby="governance-heading" className="vf-card mb-12 grid gap-4 p-6 md:grid-cols-[1fr_1.5fr] md:p-8">
          <div>
            <ShieldCheck aria-hidden="true" className="h-5 w-5 text-[var(--vf-accent)]" />
            <h2 id="governance-heading" className="mt-3 font-display text-2xl font-bold">Architecture and governance</h2>
          </div>
          <p className="self-center text-sm leading-7 text-[var(--vf-text-muted)]">The workspace sends transactions to FastAPI for model scoring and explanations. The application stores prediction records in a database and tracks model training with MLflow. Model outputs support analysts' review and do not establish fraud.</p>
        </section>
      </main>
      <footer className="border-t border-[var(--vf-border)]">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 py-6 sm:px-10"><Brand /><p className="text-sm text-[var(--vf-text-muted)]">Financial fraud detection and explainable MLOps portfolio project</p></div>
      </footer>
    </div>
  );
}
