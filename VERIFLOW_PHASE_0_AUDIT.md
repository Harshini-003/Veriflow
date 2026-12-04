# Veriflow Phase 0 technical audit

4 December 2026 · Windows · localhost

## Executive summary and scope

Veriflow is a functional fraud-analysis prototype with a React console, synchronous FastAPI inference, persisted audit rows, three CSV analysis modes, four benchmark models, SHAP and local MLflow tracking. The frontend compiles, and existing data and fitted artifacts are present. Public release is blocked by privilege assignment, shared data access, demo credentials and incomplete production database verification. Monitoring generates its current population even in the default mode. Local development and public release have different readiness gates.

The project root is the Veriflow workspace. Git resolves to the Windows user profile, on an unborn main branch, with no latest commit and no tracked project files. A remote named origin exists at that enclosing scope. Veriflow appears as an untracked directory. Audit changes are confined to this Markdown file. Runtime checks used temporary copies, isolated SQLite and temporary model/MLflow output. Existing database contents, models and source were preserved.

## Structure and installed technology

| Location | Contents |
|---|---|
| backend/app | FastAPI main/lifespan, core settings/security, API schemas and routers, SQLAlchemy connection/entities/repository, ML modules |
| backend/tests | conftest path setup plus API, auth, CSV and ML tests |
| frontend/src | App and entrypoint, nine pages, shared UI/charts, auth/theme contexts, Axios service and TypeScript response types |
| data, models, mlruns | SQLite, generator output, engineered train/test CSVs, baseline, batch exports, active joblib bundle, four candidates, arena JSON and MLflow file store |
| Root and build configuration | AGENTS.md, README.md, DEPLOYMENT.md, .env.example, .gitignore, Compose, two Dockerfiles, frontend Nginx, GitHub Actions |

Python 3.12.10, Node 24.14.0 and npm 11.9.0. Backend packages include FastAPI 0.165.0, Uvicorn 0.55.0, SQLAlchemy 2.1.9, PyMySQL 1.2.4, Pydantic 2.13.4, pydantic-settings 2.16.3, python-jose 3.5.0, Passlib 1.9.5, bcrypt 4.0.1, cryptography 50.0.0, NumPy 2.5.0, pandas 3.0.3, scikit-learn 1.9.0, imbalanced-learn 0.14.2, XGBoost 3.3.0, SHAP 0.54.1, SciPy 1.18.0, MLflow 3.18.0, joblib 1.5.3 and pytest 9.2.0. Frontend resolved React/DOM 18.3.1, React Router 6.30.6, Vite 5.4.21, TypeScript 5.9.3, Tailwind 3.4.19, Axios 1.21.1, Framer Motion 11.18.2, Recharts 2.15.4, Plotly 4.3.1 and Lucide 0.453.0. CI targets Python 3.12 and Node 20. Most Python dependencies specify only lower bounds.

## Architecture and live data flow

```mermaid
flowchart LR
  UI[React Router and Axios] --> Proxy[Vite or Nginx proxy]
  Proxy --> API[FastAPI routes]
  UI -. VITE_API_URL .-> API
  API --> Auth[JWT and database user lookup]
  API --> DB[(SQLAlchemy MySQL or SQLite)]
  API --> Predictor[Local estimator and fitted preprocessing]
  Predictor --> Explain[SHAP and narrative]
  API --> CSV[CSV profile and analysis]
  CSV --> Predictor
  CSV --> Export[Scored CSV files]
  API --> Drift[PSI and KS]
  Synthetic[Synthetic current sample] --> Drift
  Baseline[Training statistics JSON] --> Drift
  API --> Train[Training and retraining]
  Train --> Baseline
  Train --> Predictor
  Train --> MLflow[Experiment tracking and registry]
```

Startup ensures directories, selects the database, creates missing tables, loads or trains a champion, and bootstraps settings, model version history, demo users and 12 synthetic ledger entries on an empty ledger. The authenticated prediction path validates fields, reads global thresholds, engineers and transforms the row using the fitted bundle, evaluates the estimator and maps the result onto a 0–100 risk score with APPROVE/REVIEW/BLOCK tiers. SHAP and template-based explanation are computed in the request. The repository saves inputs, prediction and drivers in the audit row, which the dashboard and ledger query through the API. Preview is public and avoids ledger persistence. CSV files and dataset tables follow a separate path. Drift reads baseline statistics and synthetic current samples.

Prediction and training are request/response operations. The project has no message broker, event-driven scoring pipeline or notification service. Health exposes loaded model metadata and selected database backend, without a fresh dependency readiness probe. Default OpenAPI/docs are exposed. The generic exception handler returns the exception class and logging lacks structured audit events.

## Frontend inventory

| Route and source under frontend/src/pages | Data and interaction | Gaps |
|---|---|---|
| / — LandingPage.tsx | Navigation, theme and two scenario presets call preview; gauge and decision render the response | Fixed scores, probability, decisions and narrative when response is absent; failures silent and prior preview can linger |
| /login — LoginPage.tsx | Password and two demo roles, busy state and errors | Public Admin demo crosses the normal trust boundary |
| /signup — SignupPage.tsx | Registration form with role choice, busy/errors | Public elevated role can be selected |
| /dashboard — DashboardPage.tsx | Live KPIs and recent ledger, editable presets, scoring, risk gauge and SHAP | Fixture input, random short IDs, limited read/refresh error reporting |
| /upload — UploadAnalyzePage.tsx | CSV profile, template download, modes, target, Plotly histogram/driver visualization, analysis and export | First 250 result rows, shared driver terminology, history/detail API methods have no page caller, export failure handling limited |
| /models — ModelsPage.tsx | Arena, champion, curves, version history and promotion control | Admin UI restriction exists; initial load and promotion errors are handled unevenly |
| /monitoring — MonitoringPage.tsx | Simulated modes, feature distributions, history and retrain | Synthetic even on default mode; analytics do not measure production model performance |
| /ledger — LedgerPage.tsx | Backend pagination, filters, drawer and CSV | Shared results, uneven fetch/export error handling |
| /settings — SettingsPage.tsx | Global risk and PSI thresholds, database status and profile | Global editing accessible to analysts; uneven async error handling |

App.tsx composes BrowserRouter, providers and ProtectedRoute. AuthContext restores a localStorage token and resolves /me; logout clears browser state. Axios injects bearer auth and redirects on protected-page 401s. ThemeContext persists theme and applies a class. AppShell owns navigation and responsive chrome. Shared code includes TransactionDrawer, RiskGauge, ShapBreakdownChart, ArenaCurves, PlotlyChart, AnimatedCounter, AnimatedTabs, DecisionBadge, KpiCard and ThemeToggle. Tailwind, CSS variables and inline utility colors cover layout and chart styling. CSS includes reduced-motion handling; Framer Motion, keyboard tabs, focus management, status announcements and chart alternatives need coverage. Responsive utility classes exist; comprehensive viewport and accessibility testing remain open. API helpers for seeding and CSV history/details have no matching page caller. Transaction analysis and XAI are embedded in other screens.

## Backend API inventory

Paths below use /api unless explicitly marked. B = authenticated Admin or Risk Analyst; A = Admin; P = public. S = source-confirmed; T = addressed by existing tests with execution outcome below; H = localhost HTTP smoke targeted. All rows represent registered implementations.

| Method/path | Access | Purpose and input → response | Dependency / source under backend/app / evidence |
|---|---|---|---|
| GET /health and /api/health | P | Health → backend and active model/version | Bundle and DB state · main.py · H |
| GET /docs, /redoc, /openapi.json (root) | P | Documentation/schema | FastAPI · main.py · H for schema |
| POST /auth/signup | P | Name, email, password, role → JWT/profile, 201 | User insert and bcrypt · api/routes/auth.py · T |
| POST /auth/login | P | Email/password → JWT/profile | User lookup and bcrypt · auth.py · T |
| POST /auth/demo-login | P | Optional role → JWT/profile | Demo user lookup/create · auth.py · T |
| GET /auth/me | B | Token → user profile and API key | DB user · auth.py · T |
| POST /predict | B | TransactionRequest → risk, model, attribution, narrative | Settings, predictor, ledger · predict.py · T |
| POST /predict/preview | P | Same transaction → prediction | Predictor and default thresholds · predict.py · H |
| GET /models | B | Arena, champion, curves, global SHAP, history | Bundle and model_versions · models.py · T |
| POST /models/promote | A | Candidate key → updated arena | Candidate, bundle and DB · models.py · T |
| GET /monitoring/drift | B | Shift mode, persist → feature PSI/KS, summary and history | Baseline, generator, settings and DB · monitoring.py · T |
| POST /monitoring/retrain | B | Optional reason, samples and seed → versions and metrics | Training, MLflow, bundle and DB · monitoring.py · T |
| GET /transactions | B | Filters, limit/offset → rows, total and KPIs | Ledger · transactions.py · T |
| GET /transactions/export.csv | B | Filters → CSV | Ledger · transactions.py · T |
| POST /transactions/seed | B | Count → seed result | Generator, predictor, settings, ledger · transactions.py · S |
| GET /settings | B | Thresholds and backend | DB · transactions.py · T |
| PUT /settings | B | Risk and PSI threshold pairs → saved settings | DB and ordered validation · transactions.py · T |
| POST /datasets/profile | B | Multipart file → schema, missingness, preview and candidate labels | pandas · datasets.py · T |
| POST /datasets/upload-analyze | B | File, mode and optional target → summary and preview rows | Settings, CSV engine, disk, DB · datasets.py · T |
| GET /datasets/templates/{template_name} | P | Template name → CSV | Synthetic generators · datasets.py · T |
| GET /datasets/history | B | Latest batch summaries | Batch table · datasets.py · T |
| GET /datasets/{batch_id} | B | ID, tier, search, limit/offset → summary and rows | Batch and rows · datasets.py · T |
| GET /datasets/{batch_id}/export | B | ID → CSV attachment | Batch path and disk · datasets.py · T |

Auth and prediction have typed Pydantic response contracts; multiple data endpoints return dictionaries. Validation covers literals, ranges, email and required fields. Drift GET persists by default. Direct promotion enforces Admin, while retrain and settings accept either role. There is no logout endpoint, rollback endpoint or generic JSON batch-score route.

## Database audit and ER diagram

```mermaid
erDiagram
  USERS o|--o{ TRANSACTIONS : analyst_id
  USERS o|--o{ DATASET_BATCHES : analyst_id
  DATASET_BATCHES ||..o{ DATASET_BATCH_ROWS : logical_batch_id
  USERS {
    int id PK
    string email UK
  }
  TRANSACTIONS {
    int id PK
    string transaction_id
    int analyst_id FK
  }
  DATASET_BATCHES {
    int id PK
    string batch_id UK
    int analyst_id FK
  }
  DATASET_BATCH_ROWS {
    int id PK
    string batch_id
  }
  MODEL_VERSIONS {
    int id PK
    string version
  }
  DRIFT_REPORTS {
    int id PK
    datetime checked_at
  }
  SYSTEM_SETTINGS {
    int id PK
    float medium_threshold
  }
```

Read-only SQLite inventory found 4 users, 34 transaction/prediction rows, 3 model versions, 11 drift reports, 1 settings row, 7 batches and 260 batch rows. MySQL and ORM define all seven tables. Email and batch ID are unique; transaction identifier and model version lack unique constraints. Transactions and batches reference nullable analyst IDs with SET NULL. Batch row association is logical. SQLite engine setup does not enable FK checks. ORM indexes transaction risk tier and batch-row risk score, which the SQL DDL omits; MySQL adds separate indexes on some already-unique keys. Compare schema.sql, db/models.py and db/connection.py.

The connection manager pings MySQL with a short connect timeout, catches broad failures and falls back to SQLite with a warning. Health then reports the fallback as operational. MySQL80 was running, localhost TCP 3306 accepted connections and the configured default account failed read-only authentication with OperationalError 1045. Actual MySQL application tables and writes remain unverified. create_all initializes tables without migrations. The repository commits individual operations and closes sessions; no transaction spans a scored file and its DB rows, or model activation and registry history. Retry idempotency, restart tests, concurrent state changes and orphan export cleanup are missing. Thirteen scored CSV files existed alongside seven recorded batches; exact ownership and orphan matching were outside the read-only aggregate check.

## Authentication and security findings

JWT uses HS256 with a 720-minute default. bcrypt hashes passwords, JWT lookup resolves a database user and Admin promotion checks the database role. Tokens are stored in localStorage and logout only clears local state. API keys are issued, stored and returned; a key-based auth path was not found. Prepared ORM queries are used for ordinary filters. React text interpolation escapes normal text. Production CORS is configuration-dependent and default origins are local with broad methods and headers. Source review found the following issues. Secret values and personal/transaction rows are omitted.

| Severity | Finding | Evidence and remediation objective |
|---|---|---|
| Critical | Public authentication can assign Admin | Signup accepts role and demo can issue Admin credentials. Enforce server-side provisioning and isolate demo environments. auth.py, schemas.py, SignupPage.tsx |
| Critical | Known bootstrap credentials and permissive signing defaults | Startup and auth contain fixed demo credentials and config has a default signing secret. Require independent production secrets and gate bootstrap/demo. main.py, auth.py, config.py, Compose |
| High | Authenticated access crosses data ownership boundaries | Batch history, details and export and ledger queries omit ownership filters. Establish tenancy or documented shared scope with proper permissions. datasets.py, transactions.py, repository.py |
| High | Analysts can change active risk policy and retrain production model | Settings PUT and retrain use ordinary auth; training overwrites artifacts and reloads. Enforce policy and restrict workload. transactions.py, monitoring.py, retrain.py |
| High | Resource and sensitive-data exposure | Full upload read before 50 MiB validation, synchronous fit inside async endpoint, no rate limiting, full row/export persistence and no retention lifecycle. datasets.py, dataset_analyzer.py, main.py |
| Medium | Browser token exposure and weak session lifecycle | localStorage bearer and no server revocation or login throttling. AuthContext.tsx, security.py |
| Medium | CSV spreadsheet interpretation and long-term artifact trust | User-controlled data exported without evident formula neutralization; joblib loads executable serialization from trusted local paths. dataset_analyzer.py, predictor.py |
| Medium | Source-bound defaults, broad database fallback and insufficient audit logs | Low observability for configuration failures and state-changing actions; health can mask unavailable MySQL. config.py, connection.py, main.py |
| Low | Operational metadata and API documentation exposed publicly | Health returns model/backend; docs and schema enabled by default. main.py |

No live exploit, credential disclosure or external security test was performed. Installed vulnerability scanner coverage is unverified; pip-audit was absent.

## Datasets, ML and evaluation

| Artifact | Rows | Columns | Legitimate / fraud | Empty cells / exact duplicates |
|---|---:|---:|---:|---:|
| data/raw/transactions_synthetic.csv | 2,500 | 14 | 2,445 / 55 | 0 / 0 |
| data/processed/train.csv | 2,000 | 20 | 1,956 / 44 | 0 / 0 |
| data/processed/test.csv | 500 | 20 | 489 / 11 | 0 / 0 |

The local raw artifact is synthetic. No evidence establishes public or IEEE-CIS provenance. The pipeline accepts supported alternate schemas, maps fields into a canonical schema and generates data when needed. It engineers risk-oriented transforms, imputes and scales numeric fields, one-hot encodes categoricals with unknown handling and applies a seeded stratified 80/20 holdout. Fold SMOTE is limited to supervised training samples; preprocessing is fitted across the entire training partition before CV, disclosing fold validation distribution. SMOTE interpolates after one-hot encoding. Logistic Regression and Random Forest also use class weighting. Random split has no temporal/entity isolation and the synthetic label mechanism limits generalization.

| Algorithm | Fit | ROC-AUC | AP (labeled PR-AUC) | F1 | Precision | Recall | Reported CV AP |
|---|---|---:|---:|---:|---:|---:|---:|
| Logistic Regression | Supervised | .9996 | .9860 | .8462 | .7333 | 1.0000 | .8968 |
| XGBoost | Supervised | .9981 | .9466 | .8696 | .8333 | .9091 | .9018 |
| Random Forest | Supervised | .9974 | .9303 | .8421 | 1.0000 | .7273 | .8925 |
| Isolation Forest | Unsupervised fit, prevalence-informed contamination | .9582 | .6677 | .1887 | .1053 | .9091 | .6230 |

These figures are historical values read from models/arena_summary.json. Code calculates the corresponding holdout metrics and curves on the synthetic stratified test partition, consistent with the local split artifacts. Dataset identity is not recorded with a content hash, and historical metrics were not recomputed. All four candidates exist as joblib files and can be selected by model governance. The saved active champion is Random Forest v1.7.0, while the best stored AP belongs to Logistic Regression. Training chooses maximum holdout AP, so the same holdout serves model selection and reported evaluation. Isolation Forest “CV” is calculated on training data. ROC and PR curves are generated, but the arena does not report accuracy, confusion matrix or point FPR/FNR. F1, precision and recall use a .5 evaluation cutoff. Operational decision defaults are 40 and 70 on the 0–100 scale. No probability calibration was identified, and normalized Isolation Forest anomaly scores are presented through probability-shaped fields.

Single prediction accepts amount, merchant category, device type, card present, country mismatch, hour, weekend flag, 1h/24h transaction counts, distance from home, account age and a transaction identifier. Cross-field consistency, replay/idempotency and concurrency guarantees need work. There is genuine model inference through the persisted estimator and matching preprocessor. Performance evidence is limited to the checks below.

## Explainable AI

Tree SHAP serves Random Forest and XGBoost, Linear SHAP Logistic Regression, and Kernel SHAP an Isolation Forest anomaly function for individual scoring. The code extracts class-appropriate SHAP arrays and base value, maps engineered feature names, ranks drivers and generates narrative from positive and negative contributions. Global importance uses mean absolute attribution on a bounded sample. Output units vary by explainer, and Isolation Forest explains an anomaly function whose scale differs from the normalized display score. CSV anomaly paths use feature deviations under SHAP-like names. The UI renders attribution and risk as strong narrative claims without consistent scale or evidence qualifiers. Repeated explainer construction and broad model compatibility require dedicated tests.

## MLflow lifecycle

Local MLflow contains 62 metadata YAML files. Code creates an experiment, logs parameters, metrics and curve artifacts for the four runs, and registers the winning estimator. Production inference comes from the local joblib bundle; registry serialization logs the estimator separately from the fitted preprocessing. Manual promotion swaps a candidate, recomputes global SHAP, updates the local champion/arena and in-process predictor and records a DB version. Retraining rebuilds all candidates and reloads the active model synchronously. Historical versions, registry entries and current serving files have independent lifecycles. There is no registry alias-driven promotion, immutable rollback API, coordinated atomic publish or multi-worker reload. Existing artifacts were not promoted or replaced.

## Drift monitoring

Training baseline JSON supplies numeric distributions and a sample. PSI uses epsilon smoothing and fixed expected bins, KS compares numeric samples and reports statistic and p-value. PSI defaults are stable below .10, moderate from .10 to below .25, and critical from .25. KS alpha defaults to .05. Maximum feature PSI drives overall severity, while overall PSI also reports a mean. Empty current features are skipped, insufficient reference samples receive default KS outputs, and out-of-support discrete observations are omitted from PSI bin counts. Missingness, ties, constant features, categorical drift and repeated comparisons need coverage. API uses generated current data for all modes, including none. Drift history and visualizations exist; confirmed outcome labels, prediction drift, measured performance degradation, external alerts and automated retraining are absent.

## CSV analysis

Profiling identifies types, missingness, preview and target candidates. Standard mode uses a known schema adapter and champion. Custom supervised mode selects a binary target, fits dynamic preprocessing and a per-upload classifier, evaluates a holdout and scores the full upload including training rows. Unlabeled mode fits an Isolation Forest to the uploaded population and reports within-batch deviations. No model is deployed from custom CSV. Numeric/categorical conversion and imputation are implemented, with heuristic ID/time exclusion and alias/default mapping. Files beyond 50 MiB are rejected after read. CSV parsing supports only compatible tabular inputs and modes require usable columns and label counts. API catches validation ValueErrors and returns 422. The first 250 rows are returned, with separate batch details and full export. Persistent exports and original row payloads need retention, memory limits, ownership and cleanup controls.

## Feature completion matrix

P0 gates public access, P1 gates a reliable demonstration, P2 covers product depth. Evidence scope is detailed below.

| Module | Expected feature | Actual implementation | Status | Verification evidence | Relevant source files | Missing work | Priority |
|---|---|---|---|---|---|---|---|
| Frontend | Type checking/build | TypeScript then Vite | VERIFIED WORKING | Build exit 0 | package.json | Reduce initial bundle | P2 |
| Frontend | Route protection and navigation | Nine routes and auth context | IMPLEMENTED BUT UNVERIFIED | Source; browser scope below | App.tsx, ProtectedRoute.tsx | Full browser coverage | P1 |
| Frontend | Landing demo | Live API with fixture fallback | MOCK OR PLACEHOLDER | Source | LandingPage.tsx | Explicit demo/error state | P2 |
| Frontend | Dashboard/ledger/XAI | Live scoring, KPIs, chart and drawer | PARTIALLY IMPLEMENTED | Source/API smoke scope | DashboardPage.tsx, LedgerPage.tsx | Error, access and accessibility gaps | P1 |
| Frontend | CSV, arena, monitoring, settings | Functional API bindings and charts | PARTIALLY IMPLEMENTED | Source and tests below | UploadAnalyzePage.tsx, ModelsPage.tsx, MonitoringPage.tsx, SettingsPage.tsx | History UX, authority and live data | P1 |
| Backend | Startup, health, schema | Lifespan and registered routes | VERIFIED WORKING | Local HTTP smoke and isolated API suite | main.py | Strong readiness check | P1 |
| Database | SQLite persistence | Seven populated tables | VERIFIED WORKING | Read-only schema and counts | db/models.py, db/repository.py | Migrations, integrity and restart coverage | P1 |
| Database | MySQL primary | Driver and schema available | BLOCKED BY ENVIRONMENT | Authentication error 1045 | db/connection.py, schema.sql | Authorized integration | P0 |
| Authentication | JWT and role checks | Password login, signup, JWT, promotion guard | PARTIALLY IMPLEMENTED | Source and tests below | security.py, auth.py | Session lifecycle and role provisioning | P0 |
| Security | Demo and tenant isolation | Public Admin, shared dataset access | BROKEN | Source | auth.py, datasets.py, repository.py | Isolation and permissions | P0 |
| ML | Four-model comparison | Four candidates and training metrics | VERIFIED WORKING | Artifacts and training reached registration | train_compare.py | Evaluation split and CV integrity | P1 |
| ML | Single/batch scoring | Saved estimator and CSV modes | VERIFIED WORKING | Preview HTTP smoke and isolated API/CSV tests | predictor.py, dataset_analyzer.py | Calibration, request controls | P1 |
| ML | Stream and fraud notifications | Synchronous scoring | NOT IMPLEMENTED | Route/module inventory | app/api/routes, app/ml | Ingestion and delivery design | P2 |
| XAI | Dynamic per-row and global drivers | Real SHAP with CSV heuristics in anomaly modes | PARTIALLY IMPLEMENTED | Source and inference smoke | shap_explainer.py | Scale validation and honest labels | P1 |
| MLOps | Register, retrain, promote | MLflow plus local state and DB | PARTIALLY IMPLEMENTED | Registry logs and test scope | train_compare.py, retrain.py, predictor.py | Durable release and authorization | P0 |
| MLOps | Rollback | History only | NOT IMPLEMENTED | Source | models.py, predictor.py | Immutable snapshot and restore | P1 |
| Monitoring | Live PSI/KS | Simulated current observations | MOCK OR PLACEHOLDER | Source and drift tests | drift_detector.py | Ledger/current window | P1 |
| Monitoring | Prediction drift and performance | No labeled feedback loop | NOT IMPLEMENTED | Schema and source | drift_detector.py, db/models.py | Outcomes and performance checks | P1 |
| Testing | Backend suite | Six discovered cases | PARTIALLY IMPLEMENTED | Execution evidence below | backend/tests | Fix timing fragility and missing negative tests | P1 |
| Testing | UI lint and suite | No scripts or suites found | NOT IMPLEMENTED | package.json/source inventory | frontend | Add tests and linting | P1 |
| Docker | Full stack Compose | Config parses, daemon inaccessible | BLOCKED BY ENVIRONMENT | Docker named-pipe denial | Dockerfiles, docker-compose.yml | Runtime verification | P1 |
| GitHub | Dedicated repo and CI | Enclosing unborn Git repo, CI YAML | BROKEN | git rev-parse/status | .gitignore, ci.yml | Correct root, secret review and CI | P0 |
| Deployment | Public product demo | Local stack and documentation | PARTIALLY IMPLEMENTED | Source and local checks | DEPLOYMENT.md, vite.config.ts, nginx.conf | Secure hosting and durable MySQL/artifacts | P0 |

## Docker, environment, GitHub and deployment

Docker CLI 29.10.1 is available; Compose config validation completed with Docker user-config permission warnings. Docker Engine access failed at the named pipe, so no image build or container startup was verified. Compose uses MySQL 8.4 with init SQL, health check and named volume; FastAPI waits for MySQL health, and frontend depends only on backend startup. Nginx proxies /api and /health and applies SPA fallback. Backend health checks curl; data, models and MLflow are bind-mounted. Host port 3306 was already occupied by MySQL80. Ports 3000, 5173 and 8000 initially had no listening service. Default mappings expose host ports without an explicit loopback bind. No .dockerignore was present in the audited inventory.

Pydantic reads workspace .env or process settings and ignores extras. Only .env.example was present at root. It covers DB, JWT, MLflow, CORS and thresholds; the frontend requires VITE_API_URL at build time in its Vite environment or an API reverse proxy. APP_ENV does not isolate demo authentication. Admin provisioning, upload/compute limits, retention and explicit no-fallback production behavior have no corresponding configuration. The deployment guide documents TLS and managed services, while Compose production mode still carries demo behavior and defaults.

Git ignore covers the DB, raw/processed top-level CSV files and common model/MLflow outputs. Nested scored batch CSVs are outside the top-level processed-CSV ignore and deserve explicit exclusion. Both datasets and models are currently untracked at the enclosing Git root. The largest candidate observed was about 1.96 MB; Git publication must be scoped to the project and apply secret/data scanning before the initial commit. Workflow defines pytest and npm ci/build on main push and PR; no CI run was verified. An independent Git root and clean lockfile install should precede public publication.

Vercel is technically suitable for this Vite SPA. Production deep links need a rewrite and API routing needs an explicit proxy or a VITE_API_URL built with the correct HTTPS origin. The FastAPI service needs its own runtime, MySQL connectivity, persistent model/data/MLflow storage and configured CORS. Static hosting alone would leave backend features disconnected. Hosting cost and no-credit-card availability were not evaluated. [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite)

## Polar Glass readiness

Preserve the specified palette for a future phase. Background #EAF4FA, surface #FFFFFF, accent #087FAE, secondary #84D7EA and text #132D40. Design direction includes a premium light console, frosted panels, floating cards, silver borders, glacier charts, elegant typography, micro-interactions, crystal-like transitions, accessible risk indicators, responsive layouts and reduced motion. Primary touchpoints are index.css, tailwind.config.ts, ThemeContext.tsx, AppShell.tsx and shared KPI/tab/badge components. Landing and page-level inline Tailwind colors need token consolidation. RiskGauge, ArenaCurves, ShapBreakdownChart and PlotlyChart need consistent colors and accessible alternatives. Existing Tailwind, Framer Motion, Recharts and Plotly cover the required capabilities. No theme changes were applied.

## Maturity, technical debt and follow-on phases

| Area | Maturity |
|---|---|
| Frontend | Broad prototype, production build confirmed, UX/a11y and browser coverage incomplete |
| Backend | Coherent service, environment-dependent bootstrapping, weak production limits |
| Database | Useful SQLite persistence, primary MySQL auth blocked, no migrations |
| Auth and security | Working design foundations with release-blocking privilege and data exposure |
| ML and evaluation | Real fitted models with high synthetic metrics and weak external validity |
| CSV | Capable demonstration, lacks resource control and ownership |
| XAI | Dynamic attribution, inconsistent scales and heuristic labeling |
| MLOps | Real local tracking and registry, serving release consistency incomplete |
| Drift | Statistical demonstration, operational observation and outcomes absent |
| Testing | Existing integration suite; runtime and negative-case gaps |
| Docker | Well-defined stack, daemon verification blocked |
| Documentation | Useful setup and deployment guide with claims that require qualification |
| GitHub | Workflow present, repository scope prevents safe publication |
| Deployment | Local prototype; public release blocked |

1. Phase 1 returns the app to a safe, reproducible baseline. Fix Admin provisioning/demo isolation, ownership and write permissions, signing configuration, upload/rate limits, Git scope and data exclusions. Establish authorized MySQL integration and dependable tests.
2. Phase 2 hardens inference and model operations. Introduce migrations and idempotency, improve evaluation and calibration, package preprocessing with models, add atomic promotion/rollback and define real monitoring windows and ground-truth intake.
3. Phase 3 implements Polar Glass, accessible states and browser tests. Use an approved deployment phase later to validate end-to-end hosting, HTTPS, recovery and public demo controls.

## Commands, tests and verification evidence

Commands included scoped Git inventory (git rev-parse --show-toplevel, git status --short -- ., git ls-files -- ., git log -1, git remote), rg source scans, Get-Content and aggregate Python reads of CSV, arena JSON and SQLite using mode=ro. Runtime versions came from executable version commands, importlib.metadata and npm ls. The MySQL probe attempted only an authenticated connection and read-only query, and stopped at 1045. Docker checks used docker compose config --quiet and docker info --format '{{.ServerVersion}}'.

Frontend ran npm.cmd run build in an isolated copy using installed dependencies. TypeScript and production build completed with exit 0. Vite transformed 2,609 modules in 44.54s. Main JS was 5,680.23 kB, 1,751.26 kB gzip, with the greater-than-500-kB chunk warning. No lint or frontend test script was defined. No packages were installed.

Initial backend run used `python -m pytest backend/tests -q --disable-warnings --tb=short` from a temporary copy with SQLite and local MLflow overrides. Six collected, two test bodies executed, one passed, one failed, four setup errors, zero skipped. Errors were `PermissionError [WinError 5]` against pytest's default user temp directory. Training completed and registered a model in the isolated store, but took about 94.6s and failed the test's <60s assertion before later checks. The split/adapter test passed.

The retry used `python -m pytest backend/tests -q --basetemp=phase0-pytest --disable-warnings --tb=line -k 'not test_mlflow_training_shap_and_promotion'`. Five passed, one deselected, zero failed or skipped, with 582 warnings in 50.47s. Passing cases covered authenticated inference with SHAP and CSV ledger export, settings and manual retrain, signup/login/demo and promotion RBAC, CSV template/profile and all three analysis modes, preprocessing/adapters, and PSI/KS. Across both runs all six test bodies ran and five passed. The retry reused only the isolated artifacts produced by the first run. The full suite has no single green run. Cross-account authorization, stable latency, production database writes, migrations/restart, concurrency, full browser regression and vulnerability scanning remain unverified.

Localhost smoke used Uvicorn, Vite and Python HTTP requests against a temporary copy with the saved Random Forest v1.7.0 bundle and fresh SQLite. The first two combined launches missed their readiness windows and Vite reported `ECONNREFUSED 127.0.0.1:8000`. A separate Uvicorn launch on 127.0.0.1:8001 and a temporary Vite proxy targeting that port passed. Health returned HTTP 200 with SQLite and the expected active model, OpenAPI returned 22 application paths, and synthetic preview returned 200 with eight drivers in about 93 ms. Four concurrent preview requests all returned 200 with eight drivers, taking 235–328 ms observed client-side. This was a warm, four-request smoke. Write contention and separate SHAP timing remain unmeasured.

Headless Edge attempted / and /dashboard. Both exited with code 2147483651 and no rendered DOM, with Windows encryption and Edge registry-access errors. Browser rendering, button interactions, keyboard behavior, responsive layouts and browser console/network behavior remain unverified.

## Unresolved questions and files

Production MySQL credentials/schema, Compose runtime, restart and load guarantees, public data scope, retained CSV sensitivity, dependency advisories, registry recovery and supported browsers remain open. SQLite, model artifacts and MLflow history were inspected in place via read-only metadata or copied for runtime verification. Test/build outputs and launcher files were temporary. The only workspace deliverable is VERIFLOW_PHASE_0_AUDIT.md.
