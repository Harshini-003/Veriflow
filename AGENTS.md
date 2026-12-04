# AGENTS.md — Veriflow Engineering Conventions & Verification Rules

## 1. Monorepo Architecture & Standards
- **Backend (`backend/app`):** Python 3.11+ with strict type hints (`from __future__ import annotations`), FastAPI, Pydantic v2, SQLAlchemy 2.0, JWT (`python-jose` + `passlib[bcrypt]`), MLflow, XGBoost, and SHAP.
- **Frontend (`frontend/src`):** React 18 + Vite + TypeScript, Tailwind CSS, Lucide Icons, Recharts, Framer Motion, and Axios with JWT Bearer interceptors.
- **Centralized Configuration:** All paths, JWT settings, MLflow URIs, DB settings, and default thresholds live in `backend/app/core/config.py` (`Settings` via `pydantic-settings`). Never hardcode secrets in source or commit `.env`.

## 2. ML & Data Leakage Rules
- Always split raw data (`train_test_split(..., stratify=y)`) **before** fitting any scaler, imputer, encoder, or resampler.
- Apply `SMOTE` strictly inside Stratified CV training folds (`imblearn.pipeline.Pipeline`), never on validation/test splits.
- Compare **Logistic Regression**, **Random Forest**, **XGBoost**, and **Isolation Forest** on `roc_auc`, `pr_auc`, `f1`, `precision`, and `recall`, logging all runs to `./mlruns` and registering `veriflow-fraud-champion` in MLflow Model Registry.
- Save candidate estimators alongside the fitted preprocessor so Admins can promote any benchmarked model to production dynamically.

## 3. Database, Auth & Explainability
- Primary DB is **MySQL 8+** (`backend/schema.sql`), with automatic transparent fallback to local SQLite (`data/veriflow.db`) when MySQL is unreachable.
- RBAC roles: `Admin` and `Risk Analyst`. Model promotion (`POST /api/models/promote`) is restricted to `Admin` (`403 Forbidden` for `Risk Analyst`).
- Every `/api/predict` response includes `risk_score` (`0–100`), `fraud_probability`, `decision` (`APPROVE` / `REVIEW` / `BLOCK`), `risk_tier` (`LOW` / `MEDIUM` / `HIGH`), `top_drivers` (SHAP positive/negative), and `plain_english_explanation`.
- Drift monitoring computes **PSI** (`<0.10` Stable, `0.10–0.25` Moderate, `>=0.25` Critical) and **Kolmogorov-Smirnov** p-values against training baseline stats.

## 4. Guardrail — Localhost Verification Only (Do Not Deploy Externally)
- Prepare `Dockerfile`, `docker-compose.yml`, `.github/workflows/ci.yml`, and `DEPLOYMENT.md`, but **never** run cloud deployment, container push, or external publish commands without explicit user instruction (`"deploy now"`).
