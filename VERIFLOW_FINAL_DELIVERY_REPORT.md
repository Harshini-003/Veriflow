# Veriflow delivery report

6 December 2026

## Final publication and deployment

| Item | Result |
|---|---|
| Verified application release | `c4a8a7e397cf483791b624e3c4fb48c0ddcba47a`. Publication started from `5478b01`, and the Pages workflow was added in `7dd06ca`. |
| GitHub publication | COMPLETE AND VERIFIED. GitHub CLI authenticated as `Harshini-003`. The release reached public `main` by regular push. The repository description and 11 topics were verified. [Harshini-003/Veriflow](https://github.com/Harshini-003/Veriflow) |
| Publication checks | The credential-pattern and sensitive-file-path checks returned no candidates in the eight commits reachable from the verified application release. The local .env is ignored. The anonymous public README resolved, and all 14 public screenshot files matched the local originals byte for byte. |
| Remote release CI | COMPLETE AND VERIFIED. Both runs passed backend tests, MySQL migrations, frontend checks and the container build. GitHub reported non-blocking action runtime deprecation notices. [Release CI](https://github.com/Harshini-003/Veriflow/actions/runs/47632679825) · [Pages commit CI](https://github.com/Harshini-003/Veriflow/actions/runs/47632730848) |
| Restricted demo | COMPLETE AND VERIFIED. The build and deploy jobs passed on free GitHub Pages. Anonymous Chromium verified HTTPS 200, three app assets, mobile navigation and refresh, distinct scores and SHAP contributions for two synthetic samples, and zero API requests. [Public demo](https://harshini-003.github.io/Veriflow/) · [Pages deployment](https://github.com/Harshini-003/Veriflow/actions/runs/47632734887) |
| Full local application | The complete FastAPI and MySQL stack remains local and passed readiness. The public demo provides synthetic browser inference and explanations. Accounts, uploads, cases and governance are available in the local stack. No paid service was activated. [Local Veriflow](http://127.0.0.1:3000/) · [Local Swagger UI](http://127.0.0.1:8000/docs) |

Publication is complete. Remaining limitations apply to production validation and full-stack hosting, outside the restricted public demo. The verification sections below retain the earlier local release evidence.

## Local release verification

The full Docker Compose application was rebuilt with PyJWT and left running on localhost. The restricted portfolio build also passed its own Chromium smoke test. The release supports synthetic portfolio demonstrations. Real-world model calibration, a full accessibility audit, coordinated multi-worker governance and production monitoring with representative outcomes remain outside the verification scope.

| Check | Status | Evidence |
|---|---|---|
| Full Windows Compose profile | COMPLETE AND VERIFIED | Both images built and MySQL 8.4.13, FastAPI and Nginx reached healthy status. The check script verified the frontend, proxied readiness, MySQL health and Swagger. |
| MySQL migrations and restart | COMPLETE AND VERIFIED | Alembic remained at `0001_baseline`. Counts of 2 users, 2 transactions, 1 batch, 1 case, 3 model versions and 8 audit events matched before and after restarting all three services. The active model remained at `v1.7.0`. |
| Analyst browser workflows | COMPLETE AND VERIFIED | Chromium confirmed protected redirects, Analyst registration, genuine scoring and SHAP attribution, CSV analysis, case creation, six workspace routes, audit denial and sign-out. Dashboard rendered at desktop, tablet and phone widths. |
| Administrator browser workflows | COMPLETE AND VERIFIED | Chromium confirmed administrator login, model promotion, rollback to the original version and the audit route. |
| Classifier and anomaly labels | COMPLETE AND VERIFIED | Chromium verified the uncalibrated probability against the classifier API and the normalized anomaly score against a promoted Isolation Forest with genuine attribution. The original model was restored. |
| Frontend regression checks | COMPLETE AND VERIFIED | ESLint passed, Vitest passed 5 tests in 2 files, and normal and restricted Vite builds succeeded. npm audit reported 0 vulnerabilities. All 14 existing screenshots decoded and are linked from the README. |
| Backend regression checks | COMPLETE AND VERIFIED | Pytest passed 12 tests with 6,901 warnings in 631.40 seconds on isolated SQLite and temporary MLflow storage. Coverage includes JWT claims and expiry, authorization, ownership, inference, CSV validation, investigations, SHAP, MLflow, governance and PSI/KS. |
| Dependency security | COMPLETE WITH DOCUMENTED LIMITATIONS | The installed backend image package scan reported known vulnerabilities only in the bundled pip 25.0.1. The rebuilt image resolved pip 26.3 and a repeat scan of its installed Python packages reported no known vulnerabilities. Package advisory scans cover npm and Python packages, with operating-system and container-base advisories outside their scope. The credential-pattern and sensitive-path checks returned no candidates and .env is ignored. |
| Restricted portfolio browser | COMPLETE AND VERIFIED | At 390 px the browser scored both bundled synthetic samples, rendered explanations, refreshed and made zero API requests. |
| Estimator, SHAP and MLflow evidence | COMPLETE WITH DOCUMENTED LIMITATIONS | The four-estimator held-out benchmark and earlier MLflow and SHAP results appear below. The container uses scikit-learn 1.9.1 with artifacts saved by 1.9.0 and reports a compatibility warning. Rebuild and validate artifacts on aligned versions before external use. |
| Public repository, remote CI and restricted demo | COMPLETE AND VERIFIED | The publication table above records the final repository, CI and deployment evidence. FastAPI and MySQL are local. |

Open the [local console](http://127.0.0.1:3000/) or [Swagger UI](http://127.0.0.1:8000/docs). To reopen the application later, start Docker Desktop and run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/start-veriflow.ps1 -OpenBrowser` from the repository root. The execution policy applies only to that PowerShell process. To reproduce the browser-only demo, run `npm.cmd run build:portfolio --prefix frontend` then `npm.cmd run preview --prefix frontend -- --port 5210 --strictPort` and open [the local preview](http://127.0.0.1:5210/).

This verification began at `63d761e`. The final local release commit is the commit that records this report. To resolve its full hash after later edits, use `git log -1 --format=%H --grep="Complete verified Veriflow local release"`.

The [release checklist](docs/LOCAL_RELEASE_CHECKLIST.md) and the [deployment guide](docs/DEPLOYMENT.md) contain the scope and future publication steps. The sections below preserve historical checks and distinguish earlier test profiles.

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

The isolated 1,500-row synthetic run (seed 42, 20% holdout) produced these artifact measurements. Selection used validation average precision, while the remaining columns are held-out results.

| Model | Validation AP | Holdout ROC-AUC | Holdout AP | Precision | Recall | F1 | Balanced accuracy | Accuracy | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Logistic Regression | .8265 | .9795 | .6070 | .6667 | .5714 | .6154 | .7823 | .9833 | 291 / 2 / 3 / 4 |
| Random Forest | .7290 | .9893 | .7226 | 1.0000 | .1429 | .2500 | .5714 | .9800 | 293 / 0 / 6 / 1 |
| XGBoost | .7017 | .9932 | .8279 | .8000 | .5714 | .6667 | .7840 | .9867 | 292 / 1 / 3 / 4 |
| Isolation Forest | .6743 | .9342 | .6142 | .1091 | .8571 | .1935 | .8450 | .8333 | 244 / 49 / 1 / 6 |

The held-out sample contained 293 negatives and 7 positives. Accuracy is calculated from the saved confusion matrices.

After replacing Plotly and adding dataset history, the CSV route's generated JS chunk went from 4,801.63 kB to 19.78 kB. Recharts remains a shared 386.63 kB chunk. The measurements came from production builds on the same workstation.

## Verification record

| Check | Result |
|---|---|
| TypeScript and Vite production build | Passed with Vite 8.4.1. The final host build transformed 2,380 modules in 7.22s. |
| Baseline migration | Fresh SQLite upgrade reached `0001_baseline (head)` using the application Alembic config. |
| Investigation regression | Passed. Covers case creation, duplicate protection, outcome validation, history and cross-account denial. |
| First recovered backend run with copied saved artifacts | Five passed and two failed. MLflow/skops rejected the stored estimator's `numpy.dtype` type, causing the registration and retraining failures. Subsequent fixes explicitly allow the known type and correct the retraining repository call. |
| MLflow recovery run | Six passed and one failed. The MLflow training, SHAP and promotion test passed after the serialization fix. The remaining API retrain failure was a stale repository keyword subsequently removed. |
| Final backend suite | 7 passed with 6,906 warnings in 94.17 seconds on isolated SQLite, copied fixtures and temporary MLflow storage. It covered auth/ownership, prediction and latency telemetry, CSV, cases, training, SHAP, promotion/rollback response history, and PSI/KS. |
| Local HTTP | Readiness 200, demo login 200 with Risk Analyst and expected browser origin, five saved synthetic predictions and a ledger total of five. Observed drift correctly returned `INSUFFICIENT_DATA` for those five rows. |
| Playwright Chromium | Passed protected redirect, Analyst demo login, Analyst registration, explicit transaction scoring with SHAP, synthetic CSV upload and analysis, opening an investigation case, Analyst denial from the Admin event ledger, and sign-out. Also rendered Settings, Model Arena, monitoring, ledger and the dashboard at 1,440, 820 and 390 px widths. |
| Admin Chromium regression | Passed Admin sign-in, model promotion, rollback and visible audit history. The first run caught a blank arena after promotion; mutation responses now include the same version history as the arena GET. |
| Docker Compose | Both images built on Docker Engine 29.10.1. Nginx served the frontend, readiness and MySQL-backed API with HTTP 200. Analyst registration, genuine scoring and SHAP, and case resolution passed. After restarting all three services, login, the prediction ledger, case outcome and active model version persisted. Test containers were stopped and their volumes preserved. |
| npm audit | React Router 7.18.7 and Vite 8.4.1 resolved the previously reported advisories. The full audit reported zero with the frontend test tools installed. |
| Frontend lint and unit tests | ESLint passed. Vitest passed one file with three protected-route tests. |
| Python dependency audit | The initial scan flagged python-jose 3.5.0. A second scan of the 25 direct dependency versions, substituting PyJWT 2.15.1, reported zero findings. The advisory remains open upstream for python-jose. [GitHub advisory](https://github.com/advisories/GHSA-3qf3-8w2g-rqmx) |
| MySQL | MySQL 8.4.13 accepted the isolated connection, and Alembic reached `0001_baseline`. A separate TCP query after restart found one synthetic transaction, one resolved case, five audit events and one model version. An unavailable production MySQL endpoint raised a startup error without falling back to SQLite. |

## Repository, hosting and screenshots

The dedicated repository root is Veriflow. The original parent repository was preserved. The engineering baseline is `2c1077e` and the verified source checkpoint is `bd96f90`. Public repository URL, remote Actions status, frontend URL and backend URL remain unavailable. Publication requires an authenticated GitHub account and final public-file review. The [deployment guide](docs/DEPLOYMENT.md) records the full local MySQL profile and an isolated portfolio demo profile.

Vercel Hobby is documented for personal projects and supports a Vite SPA with rewrites. Render's free web-service filesystem is ephemeral, so it cannot supply persistent local MLflow artifacts and transaction data for the full application. Account onboarding, quotas, durable storage and the no-card requirement still need verification before selecting a host. [Vercel Hobby](https://vercel.com/docs/plans/hobby) · [Render free instances](https://render.com/docs/free)

Browser captures use synthetic demo data. [Landing](docs/screenshots/landing.png) · [Login](docs/screenshots/login.png) · [Dashboard](docs/screenshots/dashboard.png) · [Explainability](docs/screenshots/explainability.png) · [Dataset Studio](docs/screenshots/dataset-studio.png) · [Model Arena](docs/screenshots/model-arena.png) · [Drift](docs/screenshots/drift.png) · [Ledger](docs/screenshots/transaction-ledger.png) · [Investigations](docs/screenshots/investigations.png) · [Tablet](docs/screenshots/tablet.png) · [Mobile](docs/screenshots/mobile.png)

[Settings](docs/screenshots/settings.png) · [Model governance](docs/screenshots/model-governance.png) · [Admin audit ledger](docs/screenshots/audit-ledger.png)

## Startup and remaining acceptance checks

The targeted authorization and investigation rerun passed both tests, including Analyst rollback denial. The standalone MySQL container preserved its synthetic records. Compose loaded the copied Random Forest v1.7.0 fixture with a scikit-learn version warning because it was trained with 1.9.0 and the container resolved 1.9.1. Rebuild release artifacts under the intended dependency versions before public use.

Use the commands in the [README](README.md) for SQLite development and the [deployment profiles](docs/DEPLOYMENT.md) for a configured Compose startup. The tracker records current status. Full browser accessibility coverage, external CI, account-authenticated GitHub publication, and explicit deployment approval are open. Distributed throttling, full performance monitoring and registry recovery need operational validation.

| Acceptance check | State |
|---|---|
| Local application, synthetic ML/SHAP, analyst investigations | Verified in browser, HTTP and backend tests |
| MySQL migrations and stored synthetic data across restart | Verified on an isolated MySQL 8.4.13 container |
| TypeScript, unit tests, lint and npm dependency audit | Passed |
| Calibration on representative fraud outcomes and accessibility audit | Pending |
| Public GitHub and remote CI | GitHub CLI 2.106.1 was checksum-verified. No account was signed in. |
| Public demo / backend | A Vercel connection is available. A suitable no-card, end-to-end hosting arrangement has not been verified. |

Five warm synthetic prediction requests through localhost HTTP, Uvicorn and SQLite took 322–607 ms client-side, including scoring, eight explanations per result and ledger writes. This was a serial smoke on the Windows development workstation, with no controlled concurrency or isolated SHAP budget.

## Portfolio presentation

### Publication checkpoint

The restricted public portfolio build is implemented and locally verified. It preserves the Polar Glass landing page and scores two synthetic samples with a Logistic Regression model trained on generated transactions. It computes linear SHAP contributions in log-odds in the browser. Chromium verified mobile rendering, sample switching, refresh, and no API requests. Frontend lint and all five unit tests passed. The full MySQL and FastAPI profile remains separately available.

The GitHub destination exists, but GitHub CLI reported no authenticated session in the Windows account used for this run. Vercel project discovery returned 403 and requires scope authorization. No remote commit, Actions run, or live URL was verified in this run.

- GitHub's public API confirmed [Harshini-003/Veriflow](https://github.com/Harshini-003/Veriflow) exists and is public. It was empty when checked, with no main branch commit, rendered README, screenshots, or Actions runs. GitHub CLI reported no authenticated account, so push permission could not be verified.
- The JWT migration replaces python-jose with PyJWT 2.15.1 and preserves HS256 token issuance and verification. The isolated regression suite passed 7 tests in 141.41 seconds. Five targeted JWT tests also passed, covering valid sessions, expiry, and required claims. The direct dependency audit found no known vulnerabilities after substitution.
- The local Compose, browser and persistence checks above were performed before the JWT migration. The new JWT code was verified through backend tests. Existing images need to be rebuilt to include it.
- The history scan checked credential patterns, author emails, and paths for local databases, model bundles, uploads, and environment files. The author address is local-only. The tracked screenshots were generated from synthetic test accounts and transactions. The project does not distribute the private local database, upload records or joblib artifacts.
- Vercel Hobby documents a 500 MB uncompressed Python function limit. Render's free instance has ephemeral storage and idle spin-down, and Aiven has ended new free MySQL provisioning. Full no-card persistence for this application remains unverified. No public frontend or backend was deployed. [Vercel Python](https://vercel.com/docs/functions/runtimes/python) · [Render free services](https://render.com/docs/free) · [Aiven retirement](https://aiven.io/changelog/507f8b1b-dd8f-4841-ac4a-940ac492b688)

**Repository description** · Explainable fraud scoring and analyst investigations with FastAPI, React, SHAP and MLflow.

**Résumé title** · Veriflow · Explainable Fraud Detection and Model Governance

- Built a React and FastAPI fraud scoring console with a four-model synthetic benchmark and per-transaction SHAP explanations.
- Added analyst-scoped dataset and transaction access, Admin-only model governance, and an investigation workflow with review history.
- Implemented Alembic schema initialization and verified the owner-scoped investigation flow through automated API tests.
- Reduced the CSV route's generated JavaScript chunk from about 4.8 MB to 20 kB by reusing a shared chart library.

**60-second explanation.** Veriflow demonstrates the path from a transaction to an analyst decision. FastAPI validates input, loads a versioned estimator and preprocessor, computes a risk score and its explanation, and records the result. Analysts can investigate flagged activity and record a confirmed outcome. Administrators can evaluate challenger releases before activation. A synthetic dataset makes the workflow reproducible, and the UI labels the distinction between model outputs and investigated outcomes.

**Technical interview explanation.** Supervised model selection separates test assessment from validation and fits preprocessing and resampling inside the folds. Anomaly scores use a distinct response type from classifier probabilities. SHAP contributions use the native model output space so reconstruction remains meaningful. The server enforces ownership and role checks independently of the UI. MySQL defines the production database contract, and the SQLite demo can stay isolated. Persisting serving artifacts separately from experiment records simplifies local operation but requires careful backup and release coordination in hosted or multi-worker environments.
