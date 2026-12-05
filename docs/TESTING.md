# Testing

With dependencies installed, run `python -m pytest backend/tests -q --basetemp=<unique-writable-path>` against an isolated copy or isolated model, data and MLflow directories. Integration tests create SQLite databases and can train or promote test artifacts. Use `npm.cmd run build --prefix frontend` on Windows for TypeScript and production bundling.

Browser verification requires a supported browser installation. MySQL and Docker checks require an authorized local service or CI environment. See the delivery report for executed commands and observed results.

Run `npm.cmd run lint --prefix frontend` and `npm.cmd test --prefix frontend` for frontend linting and the protected-route unit tests.

The saved browser smoke at `frontend/tests/browser-smoke.cjs` expects a local isolated demo API on port 8001 and a Vite app on port 5204 with `VITE_API_URL=http://127.0.0.1:8001`. Configure `CORS_ORIGINS=http://127.0.0.1:5204` for the API. Run the script with Playwright installed and its Chromium browser available. Setting `VERIFLOW_SCREENSHOTS` enables screenshot output in the specified directory. The script uses a new demo analyst and only submits synthetic transactions.
