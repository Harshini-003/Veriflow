# Deployment profiles

## Full local application

Supply an authorized MySQL URL in .env, a unique JWT signing key and MySQL service credentials. Compose uses MySQL and runs Alembic before FastAPI. Local host ports are 3000, 8000 and 3307 by default; internal MySQL remains on 3306. Data, models and MLflow are persistent mounts.

## Restricted portfolio demo

Use the Polar Glass frontend with a separate FastAPI demo instance seeded only with synthetic data. `APP_ENV=demo` plus `DEMO_ENABLED=true` enables per-session analysts. Use an isolated database and independent signing secret. There is no public Admin. Ensure TLS, bounded workloads, retention and external CORS. The frontend may use a static SPA host with rewrites and an explicit HTTPS backend URL. No hosted demo is verified.

## Hosting constraints checked on 4 December 2026

- Vercel Hobby can host the personal Vite frontend. Configure SPA deep-link rewrites and the public HTTPS API origin at build time. [Vercel Hobby](https://vercel.com/docs/plans/hobby) · [Vite deployment](https://vercel.com/docs/frameworks/frontend/vite)
- Render documents free Python web services, idle spin-down and ephemeral files. This can be evaluated for a reset-on-restart demo with a prebuilt synthetic model, after checking memory, cold starts and account eligibility. It cannot supply persistent local model, CSV or MLflow storage on that tier. [Render free instances](https://render.com/docs/free)
- Aiven stopped accepting new free MySQL instances on 6 November 2026 and announced the end of existing free instances on 21 December 2026. Exclude that tier from a new deployment. [Aiven retirement notice](https://aiven.io/changelog/507f8b1b-dd8f-4841-ac4a-940ac492b688)
