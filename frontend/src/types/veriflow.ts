export type UserRole = "Admin" | "Risk Analyst";

export interface UserProfile {
  id: number;
  full_name: string;
  email: string;
  role: UserRole;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserProfile;
}

export interface ShapDriver {
  feature: string;
  label: string;
  shap_value: number;
  direction: "increases_risk" | "decreases_risk";
  feature_value: string | number;
}

export type DecisionType = "APPROVE" | "REVIEW" | "BLOCK";
export type RiskTier = "LOW" | "MEDIUM" | "HIGH";

export interface TransactionPayload {
  transaction_id: string;
  amount: number;
  merchant_category:
    | "grocery"
    | "retail"
    | "dining"
    | "travel"
    | "electronics"
    | "crypto_exchange"
    | "digital_goods"
    | "utilities";
  device_type:
    | "mobile_ios"
    | "mobile_android"
    | "web_desktop"
    | "pos_terminal"
    | "emulator";
  card_present: number;
  country_mismatch: number;
  hour_of_day: number;
  is_weekend: number;
  tx_count_1h: number;
  tx_count_24h: number;
  distance_from_home_km: number;
  account_age_days: number;
}

export interface PredictionResult {
  score_kind: "normalized_anomaly" | "uncalibrated_probability";
  transaction_id: string;
  fraud_probability: number;
  risk_score: number;
  decision: DecisionType;
  risk_tier: RiskTier;
  is_blocked: boolean;
  model_name: string;
  model_key: string;
  model_version: string;
  base_value: number;
  top_drivers: ShapDriver[];
  plain_english_explanation: string;
}

export interface DashboardKPIs {
  total_scanned: number;
  fraud_blocked: number;
  review_count: number;
  flagged_amount_usd: number;
  avg_risk_score: number;
  block_rate_pct: number;
  precision: number | null;
  recall: number | null;
  average_scoring_ms?: number | null;
  active_model: string;
  active_version: string;
}

export interface TransactionAuditItem {
  id: number;
  transaction_id: string;
  created_at: string;
  amount: number;
  merchant_category: string;
  device_type: string;
  card_present: boolean;
  country_mismatch: boolean;
  hour_of_day: number;
  tx_count_1h: number;
  tx_count_24h: number;
  distance_from_home_km: number;
  account_age_days: number;
  payload_json: Record<string, unknown>;
  fraud_probability: number;
  risk_score: number;
  decision: DecisionType;
  risk_tier: RiskTier;
  model_key: string;
  model_version: string;
  shap_drivers: ShapDriver[];
  plain_english_explanation: string;
}

export interface ArenaModel {
  run_id: string;
  model_key: "logistic_regression" | "random_forest" | "xgboost" | "isolation_forest";
  display_name: string;
  model_version: string;
  roc_auc: number;
  pr_auc: number;
  f1: number;
  precision: number;
  recall: number;
  cv_roc_auc: number;
  cv_pr_auc: number;
  train_seconds: number;
  roc_curve: { fpr: number[]; tpr: number[] };
  pr_curve: { recall: number[]; precision: number[] };
}

export interface ModelVersionRecord {
  id: number;
  version: string;
  model_key: string;
  display_name: string;
  mlflow_run_id: string;
  roc_auc: number;
  pr_auc: number;
  f1: number;
  precision_score: number;
  recall_score: number;
  trigger_reason: string;
  promoted_by: string;
  is_active: boolean;
  created_at: string;
}

export interface ModelsArenaResponse {
  can_rollback?: boolean;
  champion_key: string;
  champion_name: string;
  champion_version: string;
  champion_run_id: string;
  trained_at: string;
  metrics: Record<string, number>;
  global_shap: { feature: string; label: string; mean_abs_shap: number }[];
  arena_models: ArenaModel[];
  version_history: ModelVersionRecord[];
}

export interface DriftFeatureReport {
  feature: string;
  label: string;
  psi: number;
  ks_statistic: number;
  ks_pvalue: number;
  ks_drift: boolean;
  status: "STABLE" | "MODERATE" | "CRITICAL";
  baseline_mean: number;
  current_mean: number;
  bin_labels: string[];
  baseline_pct: number[];
  current_pct: number[];
}

export interface DriftStatusResponse {
  sample_size: number;
  reference_size: number;
  simulate_shift: string;
  overall_psi: number;
  max_psi: number;
  max_psi_feature: string;
  drift_detected: boolean;
  status_level: "STABLE" | "MODERATE" | "CRITICAL" | "INSUFFICIENT_DATA";
  source?: "observed" | "simulation";
  recommendation?: string;
  thresholds: {
    moderate_psi: number;
    critical_psi: number;
    ks_alpha: number;
  };
  features: DriftFeatureReport[];
  history: {
    id: number;
    checked_at: string;
    overall_psi: number;
    max_psi: number;
    max_psi_feature: string;
    status_level: string;
    drift_detected: boolean;
  }[];
}

export interface SystemSettingsResponse {
  medium_threshold: number;
  high_threshold: number;
  psi_moderate_threshold: number;
  psi_critical_threshold: number;
  database_backend: string;
  updated_at: string;
}

export interface CsvColumnInfo {
  name: string;
  kind: "numeric" | "categorical" | "timestamp_or_id";
  missing_pct: number;
  unique_count: number;
  sample_values: string[];
}

export interface CsvProfileResponse {
  filename: string;
  row_count: number;
  column_count: number;
  columns: CsvColumnInfo[];
  target_candidates: string[];
  detected_target: string | null;
  standard_schema_match: string | null;
  recommended_mode: "standard_batch" | "custom_supervised" | "unlabeled_anomaly";
  preview_rows: Record<string, unknown>[];
}

export interface DatasetBatchRowItem {
  row_index: number;
  row_identifier: string;
  amount_value: number | null;
  risk_score: number;
  decision: string;
  risk_tier: RiskTier;
  row_payload: Record<string, unknown>;
  top_drivers: ShapDriver[];
  plain_english_explanation: string;
}

export interface DatasetAnalysisResponse {
  batch_id: string;
  filename: string;
  execution_mode: "standard_batch" | "custom_supervised" | "unlabeled_anomaly";
  row_count: number;
  flagged_count: number;
  review_count?: number;
  avg_risk_score: number;
  max_risk_score: number;
  max_risk_amount: number;
  model_used: string;
  target_column: string | null;
  metrics: Record<string, number> | null;
  global_drivers: { feature: string; label: string; mean_abs_shap: number }[];
  histogram: { bin_label: string; count: number }[];
  rows: DatasetBatchRowItem[];
  total_rows: number;
}

export interface DatasetBatchHistoryItem {
  batch_id: string;
  filename: string;
  execution_mode: string;
  row_count: number;
  flagged_count: number;
  avg_risk_score: number;
  max_risk_score: number;
  model_used: string;
  created_at: string;
}
