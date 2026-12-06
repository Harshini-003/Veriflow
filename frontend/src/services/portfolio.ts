import type { PredictionResult, TransactionPayload } from "../types/veriflow";
import model from "./portfolio-model.json";

export interface PortfolioScore extends Pick<PredictionResult, "risk_score" | "fraud_probability" | "decision" | "plain_english_explanation" | "score_kind"> {
  contributions: { label: string; value: number }[];
  logOdds: number;
}

export function scorePortfolioSample(transaction: TransactionPayload): PortfolioScore {
  // Interventional linear SHAP uses the training mean as the background expectation.
  const contributions = model.features.map(({ key, label, mean, scale, weight }) => ({
    label,
    value: weight * (Number(transaction[key as keyof TransactionPayload]) - mean) / scale,
  }));
  const logOdds = contributions.reduce((sum, item) => sum + item.value, model.intercept);
  const probability = 1 / (1 + Math.exp(-logOdds));
  const score = 100 * probability;
  return {
    risk_score: score,
    fraud_probability: probability,
    score_kind: "uncalibrated_probability",
    decision: score >= 70 ? "BLOCK" : score >= 40 ? "REVIEW" : "APPROVE",
    plain_english_explanation: "Synthetic model output. The contributions below explain the score in log-odds.",
    logOdds,
    contributions: contributions.sort((a, b) => Math.abs(b.value) - Math.abs(a.value)),
  };
}
