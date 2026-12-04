# Database

MySQL is required in production; a failed configured connection stops startup. Local development uses SQLite by default. Transactions and dataset batches link to the originating analyst. Investigation cases link to a transaction and assignee and record transitions as events. Existing model version and drift records remain in the application database. Serving releases and MLflow artifacts are persisted separately.

Run `python -m alembic -c backend/alembic.ini upgrade head` against an empty authorized database. The baseline creates the initial schema including investigations and audit. Existing unversioned MySQL installations require schema reconciliation and a backup before baseline adoption. Do not run baseline DDL against legacy tables without checking their layout.
