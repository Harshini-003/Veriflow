# Veriflow — Real-Time Financial Fraud Detection & Explainable MLOps Platform

**Intelligence Beyond Risk.**

Veriflow is a portfolio fraud detection and explainable MLOps application. Analysts can score transactions, inspect model explanations, analyze CSVs and review flagged cases. Administrators govern model releases and risk thresholds. Synthetic training data keeps the demonstration reproducible.

Fraud teams need to prioritize suspicious transactions, explain why they were flagged and retain the history of human review. Veriflow connects those steps in one workspace with account-scoped records and an audit trail.

The stack uses React, TypeScript, Vite and Tailwind on the frontend, with FastAPI, SQLAlchemy, Alembic and MySQL on the backend. Scikit-learn and XGBoost implement the benchmark, SHAP explains predictions, and MLflow tracks experiments. Docker Compose runs the local stack and GitHub Actions defines the build and test jobs.

![Veriflow landing page with a live synthetic transaction preview](docs/screenshots/landing.png)

[Dashboard](docs/screenshots/dashboard.png) · [Explainability](docs/screenshots/explainability.png) · [Model Arena](docs/screenshots/model-arena.png) · [Mobile](docs/screenshots/mobile.png)

[Login](docs/screenshots/login.png) · [Dataset Studio](docs/screenshots/dataset-studio.png) · [Drift](docs/screenshots/drift.png) · [Transaction ledger](docs/screenshots/transaction-ledger.png) · [Investigations](docs/screenshots/investigations.png)

[Settings](docs/screenshots/settings.png) · [Model governance](docs/screenshots/model-governance.png) · [Audit ledger](docs/screenshots/audit-ledger.png) · [Tablet](docs/screenshots/tablet.png)

## Local development

Requires Python 3.12 and Node.js 20 or later. From the workspace root:

```powershell
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

In another terminal:

```powershell
npm.cmd ci --prefix frontend
npm.cmd run dev --prefix frontend
```

Open http://127.0.0.1:5173 for the console, or http://127.0.0.1:8000/docs for OpenAPI. The local development profile uses SQLite by default. Set `APP_ENV=demo` and `DEMO_ENABLED=true` in an isolated environment to enable Analyst demo access. To provision an administrator for a private installation, supply `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD` through its environment. Public registration always creates an Analyst.

## Full MySQL profile

Configure the values in .env.example without committing credentials. MySQL is mandatory for production and the app fails startup on a broken configured connection. For the full local stack, use `docker compose up --build` with an authorized Docker Engine and a fresh or migrated MySQL database. Compose defaults to port 3307 on the host for MySQL. See [deployment profiles](docs/DEPLOYMENT.md) and [database setup](docs/DATABASE.md).

From PowerShell with Docker Desktop running:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/start-veriflow.ps1 -OpenBrowser
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/check-veriflow.ps1
# When finished:
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/stop-veriflow.ps1
```

The containerized app uses [port 3000](http://127.0.0.1:3000/) and [API documentation on port 8000](http://127.0.0.1:8000/docs). Stopping the stack preserves its data and volumes. The separate [restricted portfolio profile](docs/DEPLOYMENT.md) runs synthetic sample inference and explanations in the browser without a backend.

## Engineering reference

- [Architecture](docs/ARCHITECTURE.md) and [API](docs/API.md)
- [Dataset and training methodology](docs/ML_PIPELINE.md), [model card](docs/MODEL_CARD.md) and [model governance](docs/MLOPS.md)
- [Security](docs/SECURITY.md), [testing](docs/TESTING.md) and [implementation tracker](docs/IMPLEMENTATION_TRACKER.md)
- [Phase 0 baseline](VERIFLOW_PHASE_0_AUDIT.md)
- [Interview guide](docs/INTERVIEW_GUIDE.md), [résumé content](docs/RESUME_CONTENT.md) and [local release checklist](docs/LOCAL_RELEASE_CHECKLIST.md)

Predictions and attributions support investigation. Confirmed outcomes come from human review. Synthetic evaluation does not establish performance on live banking data.

The [delivery report](VERIFLOW_FINAL_DELIVERY_REPORT.md#models-and-performance) contains held-out results for four estimators, the evidence from local verification and the limitations. Future work includes validation and calibration on representative outcomes, accessibility coverage and deployment checks.

Repository maintainer · [Harshini-003](https://github.com/Harshini-003)
