# Deployment profiles

## Full local application

Supply an authorized MySQL URL in .env, a unique JWT signing key and MySQL service credentials. Compose uses MySQL and runs Alembic before FastAPI. Local host ports are 3000, 8000 and 3307 by default; internal MySQL remains on 3306. Data, models and MLflow are persistent mounts.

## Restricted portfolio demo

Use the Polar Glass frontend with a separate FastAPI demo instance seeded only with synthetic data. `APP_ENV=demo` plus `DEMO_ENABLED=true` enables per-session analysts. Use an isolated database and independent signing secret. There is no public Admin. Ensure TLS, bounded workloads, retention and external CORS. The frontend may use a static SPA host with rewrites and an explicit HTTPS backend URL. No hosted demo is verified.
