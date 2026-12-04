# API

Use `/docs` or `/openapi.json` for the running application's route contract. Protected calls use an Authorization bearer token. `/health` identifies the active model. `/api/ready` probes both storage and model availability.

| Prefix | Responsibilities |
|---|---|
| /api/auth | Signup, login, demo capability and account profile |
| /api/predict | Transaction scoring and synthetic public preview |
| /api/transactions | Owned ledger, filtering and export |
| /api/datasets | CSV profile, templates, analysis, history, details and export |
| /api/models | Model arena, Admin promotion and rollback |
| /api/monitoring | Observed drift, explicit simulation and Admin challenger training |
| /api/cases | Flagged queue, open/update cases and case history |
| /api/audit | Admin event ledger |
| /api/settings | Policy read and Admin policy change |
