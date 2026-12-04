# Veriflow delivery report

4 December 2026

## Executive summary

Veriflow is a financial fraud decision-support portfolio application. This delivery adds a Polar Glass interface, stronger account and data isolation, releases and rollback for locally served models, analyst investigation cases, and observed drift monitoring. Public release requires the external verification listed below.

Phase 0 established genuine SQLite-backed scoring and found public Admin provisioning, shared batch access, simulated default drift, a MySQL authentication failure and a Git repository located outside the project. The [original audit](VERIFLOW_PHASE_0_AUDIT.md) preserves that evidence.

## Application and architecture

React, TypeScript, Vite, Tailwind, Framer Motion and Recharts serve the landing, login, registration, dashboard, dataset studio, model arena, monitoring, investigations, transaction ledger, governance events and settings. The Polar Glass theme uses glacier blue, silver borders, white surfaces and reduced-motion support. Transaction-specific explainability is integrated in the scoring and ledger views.

FastAPI validates requests, checks signed bearer authorization against stored roles, routes to the estimator or investigation service, and persists data through SQLAlchemy. Production requires a MySQL URL. SQLite supports local use, isolated tests and the explicitly configured demo profile. Alembic covers schema creation, including investigation and audit tables. The [architecture diagram](docs/ARCHITECTURE.md), [API inventory](docs/API.md) and [database guide](docs/DATABASE.md) describe the boundaries.

## Security and workflows

Public registration is Analyst-only. Public demo accounts are created individually and granted only Analyst permissions. Global settings, model promotion, rollback and retraining require Admin authorization. Dataset reads and export are owner-scoped, while transaction and investigation access follow the user and assignment policy. Upload parsing rejects oversize files, excessive columns or rows, malformed rows and incompatible champion inputs, and protects spreadsheet exports. Request identifiers and redacted server error responses support diagnosis. The [threat model](docs/SECURITY.md) records residual bearer and process-level rate-limit constraints.

Investigations start from an authorized flagged transaction. An analyst can add notes, record review state, resolve with a human-confirmed outcome, and read the authorized case history. Admins can browse filtered governance events. Confirmed outcomes are distinct from modeled risk. Operational monitoring uses a bounded recent window of permitted ledger observations and reports insufficient data below the sample threshold. Simulated shifts are explicitly selected. Population-level model performance requires representative outcomes.

## Models and performance

The pipeline supports Logistic Regression, Random Forest, XGBoost and Isolation Forest. Preprocessing and resampling are confined to training folds; model ranking uses validation results. The data origin is Veriflow's seeded generator; no external dataset is included. Historical synthetic benchmark figures and the prior Random Forest v1.7.0 results are in the Phase 0 audit, with their original limitations. SHAP carries model output-space metadata. The Isolation Forest score represents anomaly rank on a normalized scale. MLflow logs candidate results, while approved inference uses the trusted local release bundle. Retraining stages a challenger for explicit review.

After replacing Plotly on the CSV route, its generated JS chunk went from 4,801.63 kB to 18.24 kB. Recharts remains a shared 386.63 kB chunk. Both measurements came from production builds on the same workstation. They measure bundle size rather than rendered performance.

## Verification record

| Check | Result |
|---|---|
| TypeScript and Vite production build after chart replacement | Passed. Vite transformed 2,609 modules in 16.32s. |
| Baseline migration | Fresh SQLite upgrade reached `0001_baseline (head)` using the application Alembic config. |
| Investigation regression | Passed. Covers case creation, duplicate protection, outcome validation, history and cross-account denial. |
| First recovered backend run with copied saved artifacts | Five passed and two failed. MLflow/skops rejected the stored estimator's `numpy.dtype` type, causing the registration and retraining failures. Subsequent fixes explicitly allow the known type and correct the retraining repository call. |
| Docker Compose | Configuration validation used temporary placeholder settings. Docker Engine rejected access via its Windows named pipe. Image builds, container startup and persistence are unverified. |
| MySQL | Phase 0 reported error 1045 against previous application defaults. No authorized replacement account or usable Docker Engine was available for a fresh primary database check. |

## Repository, hosting and screenshots

The dedicated repository root is Veriflow. The original parent repository was preserved. Public repository URL, remote Actions status, frontend URL and backend URL are unavailable until a verified publication. No screenshot is included without a successful rendered browser capture. The [deployment guide](docs/DEPLOYMENT.md) records the full local MySQL profile and an isolated portfolio demo profile.

Vercel Hobby is documented for personal projects and supports a Vite SPA with rewrites. Render's free web-service filesystem is ephemeral, so it cannot supply persistent local MLflow artifacts and transaction data for the full application. Account onboarding, quotas, durable storage and the no-card requirement still need verification before selecting a host. [Vercel Hobby](https://vercel.com/docs/plans/hobby) · [Render free instances](https://render.com/docs/free)

## Startup and remaining acceptance checks

Use the commands in the [README](README.md) for SQLite development and the [deployment profiles](docs/DEPLOYMENT.md) for a configured Compose startup. The tracker records local test details and current blockers. The remaining production gates include authorized MySQL persistence across restart, Docker image/runtime tests, browser screenshot and accessibility coverage, external CI, account-authenticated GitHub publication, and explicit deployment approval. Distributed throttling, full performance monitoring and registry recovery need operational validation.

## Portfolio presentation

**Repository description** · Explainable fraud scoring and analyst investigations with FastAPI, React, SHAP and MLflow.

**Résumé title** · Veriflow · Explainable Fraud Detection and Model Governance

- Built a React and FastAPI fraud scoring console with a four-model synthetic benchmark and per-transaction SHAP explanations.
- Added analyst-scoped dataset and transaction access, Admin-only model governance, and an investigation workflow with review history.
- Implemented Alembic schema initialization and verified the owner-scoped investigation flow through automated API tests.
- Reduced the CSV route's generated JavaScript chunk from about 4.8 MB to 18 kB by reusing a shared chart library.

**60-second explanation.** Veriflow demonstrates the path from a transaction to an analyst decision. FastAPI validates input, loads a versioned estimator and preprocessor, computes a risk score and its explanation, and records the result. Analysts can investigate flagged activity and record a confirmed outcome. Administrators can evaluate challenger releases before activation. A synthetic dataset makes the workflow reproducible, and the UI labels the distinction between model outputs and investigated outcomes.

**Technical interview explanation.** Supervised model selection separates test assessment from validation and fits preprocessing and resampling inside the folds. Anomaly scores use a distinct response type from classifier probabilities. SHAP contributions use the native model output space so reconstruction remains meaningful. The server enforces ownership and role checks independently of the UI. MySQL defines the production database contract, and the SQLite demo can stay isolated. Persisting serving artifacts separately from experiment records simplifies local operation but requires careful backup and release coordination in hosted or multi-worker environments.
