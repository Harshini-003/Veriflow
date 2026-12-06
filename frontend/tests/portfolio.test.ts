import { expect, it } from "vitest";
import type { TransactionPayload } from "../src/types/veriflow";
import model from "../src/services/portfolio-model.json";
import { scorePortfolioSample } from "../src/services/portfolio";

const sample: TransactionPayload = {
  transaction_id: "SYNTHETIC", amount: 54.9, merchant_category: "grocery",
  device_type: "pos_terminal", card_present: 1, country_mismatch: 0, hour_of_day: 15,
  is_weekend: 0, tx_count_1h: 1, tx_count_24h: 2, distance_from_home_km: 3.1,
  account_age_days: 1520,
};

it("reconstructs the model log-odds from its baseline and individual contributions", () => {
  const result = scorePortfolioSample(sample);
  const output = model.intercept + result.contributions.reduce((total, driver) => total + driver.value, 0);
  expect(result.logOdds).toBeCloseTo(output, 10);
  expect(result.fraud_probability).toBeCloseTo(1 / (1 + Math.exp(-output)), 10);
  expect(result.score_kind).toBe("uncalibrated_probability");
  expect(result.risk_score).toBeLessThan(100);
  expect(result.risk_score).toBeGreaterThan(0);
});

it("scores the two synthetic scenarios differently", () => {
  const other = { ...sample, amount: 4780, card_present: 0, country_mismatch: 1,
    tx_count_1h: 5, tx_count_24h: 9, distance_from_home_km: 2450, account_age_days: 42 };
  expect(scorePortfolioSample(other).risk_score).toBeGreaterThan(scorePortfolioSample(sample).risk_score);
});
