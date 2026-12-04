# Testing

With dependencies installed, run `python -m pytest backend/tests -q --basetemp=<unique-writable-path>` against an isolated copy or isolated model, data and MLflow directories. Integration tests create SQLite databases and can train or promote test artifacts. Use `npm.cmd run build --prefix frontend` on Windows for TypeScript and production bundling.

Browser verification requires a supported browser installation. MySQL and Docker checks require an authorized local service or CI environment. See the delivery report for executed commands and observed results.
