-- Veriflow Enterprise MySQL 8+ Schema
CREATE DATABASE IF NOT EXISTS veriflow
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE veriflow;

CREATE TABLE IF NOT EXISTS users (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(160) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL DEFAULT 'Risk Analyst',
    api_key VARCHAR(64) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_users_email (email)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS transactions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    transaction_id VARCHAR(64) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    amount DOUBLE NOT NULL,
    merchant_category VARCHAR(64) NOT NULL,
    device_type VARCHAR(64) NOT NULL,
    card_present TINYINT(1) NOT NULL,
    country_mismatch TINYINT(1) NOT NULL,
    hour_of_day INT NOT NULL,
    tx_count_1h INT NOT NULL,
    tx_count_24h INT NOT NULL,
    distance_from_home_km DOUBLE NOT NULL,
    account_age_days INT NOT NULL,
    payload_json JSON NOT NULL,
    fraud_probability DOUBLE NOT NULL,
    risk_score DOUBLE NOT NULL,
    decision VARCHAR(16) NOT NULL,
    risk_tier VARCHAR(16) NOT NULL,
    model_key VARCHAR(64) NOT NULL,
    model_version VARCHAR(32) NOT NULL,
    shap_drivers_json JSON NOT NULL,
    plain_english_explanation TEXT NOT NULL,
    analyst_id BIGINT NULL,
    INDEX idx_tx_id (transaction_id),
    INDEX idx_tx_created (created_at),
    INDEX idx_tx_decision (decision),
    INDEX idx_tx_risk_score (risk_score),
    CONSTRAINT fk_tx_user FOREIGN KEY (analyst_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS model_versions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    version VARCHAR(32) NOT NULL,
    model_key VARCHAR(64) NOT NULL,
    display_name VARCHAR(64) NOT NULL,
    mlflow_run_id VARCHAR(64) NOT NULL,
    roc_auc DOUBLE NOT NULL,
    pr_auc DOUBLE NOT NULL,
    f1 DOUBLE NOT NULL,
    precision_score DOUBLE NOT NULL,
    recall_score DOUBLE NOT NULL,
    trigger_reason VARCHAR(128) NOT NULL,
    promoted_by VARCHAR(120) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_mv_created (created_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS drift_reports (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    checked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    sample_size INT NOT NULL,
    overall_psi DOUBLE NOT NULL,
    max_psi DOUBLE NOT NULL,
    max_psi_feature VARCHAR(64) NOT NULL,
    drift_detected TINYINT(1) NOT NULL,
    status_level VARCHAR(24) NOT NULL,
    feature_metrics_json JSON NOT NULL,
    INDEX idx_drift_checked (checked_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS system_settings (
    id INT PRIMARY KEY,
    medium_threshold DOUBLE NOT NULL DEFAULT 40.0,
    high_threshold DOUBLE NOT NULL DEFAULT 70.0,
    psi_moderate_threshold DOUBLE NOT NULL DEFAULT 0.10,
    psi_critical_threshold DOUBLE NOT NULL DEFAULT 0.25,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dataset_batches (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    batch_id VARCHAR(64) NOT NULL UNIQUE,
    filename VARCHAR(255) NOT NULL,
    execution_mode VARCHAR(32) NOT NULL,
    row_count INT NOT NULL,
    flagged_count INT NOT NULL,
    avg_risk_score DOUBLE NOT NULL,
    max_risk_score DOUBLE NOT NULL,
    max_risk_amount DOUBLE NOT NULL,
    model_used VARCHAR(128) NOT NULL,
    target_column VARCHAR(64) NULL,
    schema_profile_json JSON NOT NULL,
    metrics_json JSON NULL,
    global_shap_json JSON NOT NULL,
    histogram_json JSON NOT NULL,
    scored_csv_path VARCHAR(512) NOT NULL,
    analyst_id BIGINT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_batch_id (batch_id),
    INDEX idx_batch_created (created_at),
    CONSTRAINT fk_batch_user FOREIGN KEY (analyst_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dataset_batch_rows (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    batch_id VARCHAR(64) NOT NULL,
    row_index INT NOT NULL,
    row_identifier VARCHAR(128) NOT NULL,
    amount_value DOUBLE NULL,
    risk_score DOUBLE NOT NULL,
    decision VARCHAR(32) NOT NULL,
    risk_tier VARCHAR(16) NOT NULL,
    row_payload_json JSON NOT NULL,
    shap_drivers_json JSON NOT NULL,
    plain_english_explanation TEXT NOT NULL,
    INDEX idx_batch_row_bid (batch_id),
    INDEX idx_batch_row_tier (risk_tier)
) ENGINE=InnoDB;
