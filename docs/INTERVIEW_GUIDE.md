# Veriflow interview guide

Veriflow is a financial fraud analysis portfolio application. A React client calls a FastAPI service that performs inference and writes transactions, cases and governance records through SQLAlchemy. The Docker release uses MySQL, while MLflow tracks offline experiments. The Polar Glass interface presents results for analyst review.

## 30-second introduction

I built Veriflow to demonstrate how fraud detection fits into an analyst's workflow. An analyst can score a transaction or upload a batch, see which features contributed to the model output, and record the outcome of a flagged case. Administrators can compare models and change the active version with an audit record. The benchmark uses synthetic data.

## One-minute explanation

Veriflow starts with a synthetic transaction and carries it through validation, feature preparation, scoring and explanation. An analyst can inspect a flagged result in the ledger, create a case and record a human-reviewed outcome. The training pipeline compares supervised classifiers and an anomaly detector against held-out synthetic labels. MLflow logs experiments while FastAPI serves the locally approved model bundle. MySQL retains users, transactions, investigations and governance history across restarts. A separate browser demo showcases the model without needing a backend or account.

## Technology choices

React and TypeScript handle the typed dashboard and forms, with Vite for builds and Tailwind for the Polar Glass design system. FastAPI exposes validated request and response contracts and generates OpenAPI. SQLAlchemy and Alembic handle relational access and repeatable MySQL migrations. Scikit-learn and XGBoost supply baseline and boosted estimators. SHAP provides feature attribution and MLflow tracks training artifacts. Docker Compose starts the runtime services together, while the checked-in GitHub Actions workflow defines repeatable build and test jobs.

## Technical questions

1. **What problem does Veriflow solve?** It helps analysts prioritize suspicious transactions and inspect the features behind a model result before recording an investigation outcome.
2. **Why separate the client and API?** The API owns validation, authorization and inference. The client handles interaction and presentation and can be deployed independently in restricted portfolio mode.
3. **How does a prediction move through the system?** The API validates the transaction, loads the active model bundle, applies its fitted preprocessing, infers a score, generates an explanation and persists the result.
4. **Why is preprocessing saved with the model?** Inference must apply the same feature ordering and transformations learned during training.
5. **What causes data leakage?** Learning preprocessing statistics from test data or resampling before splitting can expose validation information to the training process.
6. **Where should SMOTE run?** Inside the training portion of each stratified fold. Validation and held-out data retain their original class distribution.
7. **Why stratify the split?** Fraud is uncommon, so maintaining class proportions makes evaluation splits more comparable.
8. **Why compare several estimators?** Logistic Regression is a linear baseline, Random Forest and XGBoost can learn nonlinear patterns, and Isolation Forest provides an anomaly detection baseline.
9. **How do you evaluate Isolation Forest?** Fit it without labels, then compare its continuous anomaly scores against labels on held-out data where labels exist.
10. **Why use PR-AUC?** Precision and recall emphasize performance on the positive class, which matters when fraud is rare.
11. **What does ROC-AUC measure?** It summarizes ranking performance across thresholds using true positive and false positive rates.
12. **What does the confusion matrix add?** It shows the absolute counts of missed fraud and false alerts at the selected decision threshold.
13. **Can you treat the displayed score as a probability?** A model output may be mapped to a risk score, but real-world probability interpretation requires calibration and representative validation data.
14. **What do synthetic evaluation results establish?** They show the pipeline can learn and be evaluated reproducibly under the generator's assumptions. Banking performance requires independent real-world validation.
15. **What does SHAP contribute?** It estimates how transformed features move the explained model output relative to a reference value.
16. **Does SHAP establish causation?** Its attributions describe the model's behavior relative to a background distribution. Correlated features and the chosen model affect interpretation.
17. **Why use an explainer appropriate to each estimator?** Different model families expose different structures and outputs. Explanations must match the selected model and its preprocessing.
18. **What is tracked in MLflow?** Offline experiments record estimator configuration, evaluation metrics and artifacts for comparison and reproducibility.
19. **How are predictions served?** The FastAPI process uses local model bundles. MLflow documents training and registry activity.
20. **What makes promotion a governance action?** It changes the model applied to future transactions, requires administrative authorization and creates an audit record.
21. **What is rollback for?** It restores a previously approved model after an unsuitable promotion or a regression.
22. **Why use Alembic?** Versioned migrations make schema changes reproducible across fresh and existing databases.
23. **Why use MySQL in the release?** It provides durable relational storage with constraints and transactions for users, investigations and model governance.
24. **What is SQLite used for?** It supports explicit development and test configurations that do not require a MySQL server.
25. **How are passwords handled?** The backend hashes passwords and verifies submitted credentials against the hash. JWT signing secrets are supplied through the runtime environment.
26. **What controls analyst access?** The API verifies JWT claims, identifies the database user, applies role restrictions and scopes owned data to that user.
27. **Why check ownership on the API?** Direct requests can bypass the interface, so the server must enforce isolation for every protected resource.
28. **How is a CSV batch handled?** The server validates the upload and records row errors, runs inference for accepted rows, and persists results under the submitting account.
29. **What does PSI measure?** It compares the proportions of values in feature bins between a baseline and current observations.
30. **What does the KS test add?** It compares empirical distributions and provides a statistic and p-value for their difference.
31. **Can input drift prove model quality dropped?** Drift signals changed observations. Performance monitoring needs reliable outcome labels.
32. **What belongs in an audit log?** Security and governance events need an actor, action, affected resource and time. Authentication secrets and raw credentials should stay out.
33. **What does the restricted demo demonstrate?** Visitors can explore the interface and sample synthetic inference without creating persistent accounts or sharing data with a backend.
34. **What would you validate before institutional use?** Evaluate real representative outcomes, calibration, drift thresholds, operational resilience, lineage, access controls and governance requirements with the institution.

See the [model card](MODEL_CARD.md), [architecture](ARCHITECTURE.md), [ML pipeline](ML_PIPELINE.md), and [delivery report](../VERIFLOW_FINAL_DELIVERY_REPORT.md) for evidence and limitations.
