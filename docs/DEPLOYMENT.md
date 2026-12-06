# Deployment profiles

## Full local application

Supply an authorized MySQL URL in .env, a unique JWT signing key and MySQL service credentials. Compose uses MySQL and runs Alembic before FastAPI. Local host ports are 3000, 8000 and 3307 by default; internal MySQL remains on 3306. Data, models and MLflow are persistent mounts.

## Restricted portfolio demo

The restricted public build runs an exported Logistic Regression model in the browser on two synthetic samples. It scores each sample on demand and computes interventional linear SHAP contributions in log-odds against training means. Since the model was fitted on synthetic data with class weighting, the outputs are illustrative risk estimates. This profile has no API, account system, database, CSV upload, governance, or investigation endpoints. It sends no transaction data to a server.

Set the Vercel project root to `frontend` and select a confirmed Hobby scope. The checked-in configuration runs `npm run build:portfolio` and publishes `dist`. The regular `npm run build` and the Docker workflow still use the full application. To reproduce the small model, set `PYTHONPATH=backend` and run `python -m app.ml.export_portfolio` from the repository root.

## Hosting constraints checked on 4 December 2026

- Vercel Hobby can host the personal Vite frontend. Configure SPA deep-link rewrites and the public HTTPS API origin at build time. [Vercel Hobby](https://vercel.com/docs/plans/hobby) · [Vite deployment](https://vercel.com/docs/frameworks/frontend/vite)
- Render documents free Python web services, idle spin-down and ephemeral files. This can be evaluated for a reset-on-restart demo with a prebuilt synthetic model, after checking memory, cold starts and account eligibility. It cannot supply persistent local model, CSV or MLflow storage on that tier. [Render free instances](https://render.com/docs/free)
- Aiven stopped accepting new free MySQL instances on 6 November 2026 and announced the end of existing free instances on 21 December 2026. Exclude that tier from a new deployment. [Aiven retirement notice](https://aiven.io/changelog/507f8b1b-dd8f-4841-ac4a-940ac492b688)

## Publish a future release

After authorizing publication, run `gh auth login --hostname github.com --web`, then verify `gh auth status` and `gh api user --jq .login`. Confirm the expected account and the configured origin with `git remote -v`. Check the history before pushing. Push with `git push -u origin main`, then use `gh run list --branch main` and `gh run watch RUN_ID --exit-status` to verify remote CI.

For Vercel, import the authorized repository into an eligible Hobby project and use the frontend root and portfolio build defined above. Verify the deployment in Chromium and confirm it sends no API requests.

For GitHub Pages, enable GitHub Actions as the Pages source and upload the Vite dist directory as a Pages artifact from a dedicated workflow. For a project site, build with `npm run build:portfolio -- --base=/Veriflow/` from frontend so generated asset paths use the repository prefix. Use the published directory root to open the restricted demo. Validate the asset URLs and sample controls after publication.

Persistent full-stack hosting requires a durable MySQL database, trusted model artifacts and persistent upload and MLflow storage, plus sufficient CPU and memory for scoring and training. Verify billing and account eligibility before enabling any provider or integration.
