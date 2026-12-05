# Veriflow

**Intelligence Beyond Risk.**

Veriflow is a portfolio fraud detection and explainable MLOps application. Analysts can score transactions, inspect model explanations, analyze CSVs and review flagged cases. Administrators govern model releases and risk thresholds. Synthetic training data keeps the demonstration reproducible.

![Veriflow landing page with a live synthetic transaction preview](docs/screenshots/landing.png)

[Dashboard](docs/screenshots/dashboard.png) · [Explainability](docs/screenshots/explainability.png) · [Model Arena](docs/screenshots/model-arena.png) · [Mobile](docs/screenshots/mobile.png)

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

## Engineering reference

- [Architecture](docs/ARCHITECTURE.md) and [API](docs/API.md)
- [Dataset and training methodology](docs/ML_PIPELINE.md), [model card](docs/MODEL_CARD.md) and [model governance](docs/MLOPS.md)
- [Security](docs/SECURITY.md), [testing](docs/TESTING.md) and [implementation tracker](docs/IMPLEMENTATION_TRACKER.md)
- [Phase 0 baseline](VERIFLOW_PHASE_0_AUDIT.md)

Predictions and attributions support investigation. Confirmed outcomes come from human review. Synthetic evaluation does not establish performance on live banking data.
