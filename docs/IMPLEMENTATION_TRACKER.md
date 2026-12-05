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

## Verification checkpoint

- The baseline Alembic migration reached its head revision on fresh SQLite.
- Case creation, review outcomes, history and ownership passed the targeted TestClient test.
- The recovered backend suite with copied fitted artifacts reached 5 of 7 tests passing. Two failed in MLflow registration due to the known `numpy.dtype` type; the allowlist was corrected. The retraining call's unsupported repository argument was also removed. Reverification is in progress.
- Two production frontend builds passed. Replacing the Plotly CSV route chart reduced the route chunk from 4,801.63 kB to 18.24 kB, with shared Recharts at 386.63 kB. Added audit page and dataset history/delete, and corrected the audit page's initially unused JSX import.
- Docker config parsed with isolated values. Direct Docker Engine access fails with Windows named-pipe permission denial. Authorized MySQL credentials and GitHub sign-in remain external prerequisites.
- Saved initial staging only after verifying the root and reviewing file categories. Staging requires an approval-limited command because the default session cannot write the Git index. The repository trust exception is command-scoped.

- Initial engineering checkpoint: `2c1077e` on main.
- Corrected backend suite: 7 passed, 5,760 warnings in 65.59s on isolated SQLite and temporary MLflow data.
- Local HTTP verified readiness, Analyst demo auth, genuine RF inference and SHAP, five persisted ledger rows and observed drift sample handling.
- Playwright Chromium rendered the landing, main protected pages and mobile dashboard, verifying a protected redirect and demo login. Browser scoring revealed a decimal form constraint, which was corrected for both amount and distance.

- The saved Chromium test passed after the dashboard decimal constraint fixes. It exercised scoring and attribution, CSV upload and analysis, investigation creation, protected routing, demo Analyst sign-in and sign-out. Screenshots were captured at desktop, tablet and mobile widths.
- The production npm audit returned zero vulnerabilities after the React Router upgrade. A separate full audit identified development tooling advisories under Vite; remediation and rebuild started.

Next action: verify the full npm audit and build, then commit the verification evidence. MySQL/Docker and GitHub account access remain external gates.

## 5 December release verification

- Vite 8.4.1 and React Router 7.18.7 are saved. Production build passed in 20.36 seconds, and the full npm audit reported zero advisories before the addition of the requested lint/unit tooling.
- Docker Engine 29.10.1 works under the Windows account. Fresh Compose project `veriflow-verify-f0d25aba` is downloading its base image layers. An independent fresh MySQL 8.4 migration/persistence check was also started.
- The verified Git root is Veriflow. Baseline commit `2c1077e` uses a non-personal local author. No GitHub CLI, token, remote or authenticated account was found. GitHub sign-in was requested. No external deployment was attempted.
- Next checkpoint: collect Docker/MySQL and Python audit results, validate frontend lint/unit scripts, and record the local release commit.
- Confirmed directly before the execution connection reset: isolated MySQL 8.4.13 connected, Alembic reached `0001_baseline (head)`, and both targeted authorization/investigation tests passed. Compose had reached frontend `npm ci` and Debian package downloads. Check the named Docker projects before retrying any create or restart command.
- An independent post-restart TCP query confirmed one synthetic transaction, one resolved case, five audit events and one model version remained in isolated MySQL. The container was stopped without deleting data.
- Frontend ESLint passed, Vitest passed 3/3, and full npm audit returned zero. Python audit scanned 25 direct dependencies and found one open upstream python-jose advisory. Configuration now accepts HS256 only, with a private symmetric secret.
- Local release candidate commit: `618e559`. The remaining local changes include the new frontend test tooling, JWT setting hardening and verification notes. Full Compose was resumed with a temporary build log.
- Release verification source commit: `f49dbec3`. The final host build passed in 7.22 seconds. A production connection pointed at an unavailable MySQL endpoint raised an OperationalError wrapped in the application's startup error and did not switch databases.
- Extended Chromium passed with Vite 8, including Analyst registration and denied Admin audit access. A separate Admin smoke caught and then verified the fix for missing mutation-response version history. Admin promotion, rollback and audit history passed in Chromium. Screenshots include the governance and audit views.
- GitHub CLI 2.106.1 was downloaded and checksum-verified. `gh auth status` reported no signed-in account. The Vercel connection responded to read-only account discovery.
- Governance source and browser checkpoint: `bd96f90`. The latest isolated backend test rerun passed all 7 cases in 94.17 seconds, including the promotion/rollback history regression.
- Both isolated Compose images built. MySQL, backend and frontend reached healthy status. Nginx root, API readiness and MySQL-backed model health all returned HTTP 200. The copied model fixture produced a scikit-learn version warning (training 1.9.0, runtime 1.9.1). The follow-up Compose workflow checks authentication and restart persistence before cleanup.

- Full Compose restart verification passed. Analyst signup, scoring with SHAP and case resolution worked through Nginx. Login, transaction history, the resolved outcome and the active model version survived restart. The isolated project was stopped and volumes preserved. Publication remains blocked by GitHub authentication.

## Publication checkpoint

- The exact public destination exists and GitHub reports it is empty. Neither GitHub CLI authentication nor push permission was available in the Windows account check.
- PyJWT 2.15.1 replaces the affected python-jose dependency. Isolated backend suite: 7 passed. Focused JWT suite: 5 passed. Direct Python dependency audit: zero findings against the audited versions.
- The full local stack stays on MySQL in production. Public hosting and live browser verification await publication, deployment approval, and a confirmed no-card backend configuration.
