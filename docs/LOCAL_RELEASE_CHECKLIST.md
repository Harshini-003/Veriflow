# Local release checklist

| Area | Status | Evidence or remaining check |
|---|---|---|
| Polar Glass interface and screenshots | COMPLETE WITH DOCUMENTED LIMITATIONS | Prior Chromium screenshots cover 14 views and breakpoints. Structured accessibility testing remains limited. |
| JWT, roles and account isolation | COMPLETE WITH DOCUMENTED LIMITATIONS | API regression exercises expiry, roles and ownership. Local bearer handling and rate-limiting scope are documented. |
| Synthetic scoring, SHAP and four-model comparison | COMPLETE WITH DOCUMENTED LIMITATIONS | Synthetic held-out metrics and attribution verification appear in the delivery report. Real-world calibration remains open. |
| CSV, ledger, investigations and admin governance | COMPLETE WITH DOCUMENTED LIMITATIONS | Backend and Chromium verification cover principal workflows. See the delivery report for scope. |
| Observational drift | COMPLETE WITH DOCUMENTED LIMITATIONS | Tests cover PSI and KS. Sparse windows return an insufficient-data state. Real outcome labels are needed for production performance monitoring. |
| MySQL migrations and persistence | COMPLETE AND VERIFIED | All Compose services reached healthy status and MySQL row counts and the active model matched across restart. |
| Startup, health check and documentation | COMPLETE AND VERIFIED | Tested the Windows startup and check scripts with Docker Desktop and MySQL. |
| Stop helper | COMPLETE AND VERIFIED | Compose stopped all three services. The same project was started again and reached healthy status with the original active model. |
| Restricted portfolio demo | COMPLETE WITH DOCUMENTED LIMITATIONS | The browser-only demo uses bundled synthetic samples and has no persistent accounts or backend. |
| GitHub publication, remote Actions and external deployment | PENDING EXTERNAL ACCESS | This release is local. See the deployment guide for publication and hosting steps. |
| Banking validation and regulatory readiness | INCOMPLETE | Independent representative data, calibration, infrastructure testing and operational controls remain outside the verified scope. |

See the [delivery report](../VERIFLOW_FINAL_DELIVERY_REPORT.md) and [testing guide](TESTING.md).
