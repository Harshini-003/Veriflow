# Implementation tracker

Branch: main. Repository root is Veriflow. Parent repository was left alone. Initial checkpoint had no commit.

| Area | State | Evidence, limitations and next work |
|---|---|---|
| Security | Implemented, verification running | Auth roles, explicit demo, owned batch and transaction queries, Admin governance, bounded uploads and authorization tests. |
| Polar Glass | Implemented, build verified | Route-level chunks and new cases screen. First resumed build passed. Real browser screenshots and accessibility coverage open. |
| Database | SQLite tests running, MySQL blocked | Fail-fast production configuration, baseline migration and Compose migration command. Docker named-pipe access denied. MySQL application credentials still needed. |
| Inference and governance | Implemented, verification running | Versioned releases, staged retraining, rollback and SHAP output-space metadata. |
| Investigations and drift | Implemented, verification running | Owner/assignee case controls and history, observed drift with insufficient-data status, explicit simulated views. |
| Documentation | In progress | README, deployment profiles and engineering reference. Handover must disclose outstanding checks. |
| CI and publication | Local workflow changes; external blocked | GitHub CLI/account unavailable. Release deployment requires explicit repository approval. |

Next action: collect migration, backend and build results; fix failed checks, then exercise local HTTP and browser. Keep models, uploads, database files and secrets out of Git.
