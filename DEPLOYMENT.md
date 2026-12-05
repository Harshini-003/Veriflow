# Deployment

See [deployment profiles](docs/DEPLOYMENT.md) for Compose and an isolated public demo architecture. See [database migrations](docs/DATABASE.md) before applying schema changes to an existing deployment.

Keep secrets in the runtime environment. Set an explicit HTTPS origin for the frontend and backend, and require authorized MySQL in production. The repository conventions require explicit deployment approval.
