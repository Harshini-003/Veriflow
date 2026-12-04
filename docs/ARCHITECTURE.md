# Architecture

```mermaid
flowchart LR
    Browser --> Proxy[Vite or Nginx]
    Proxy --> API[FastAPI]
    API --> DB[(MySQL or local SQLite)]
    API --> Inference[Estimator, preprocessor and SHAP]
    API --> Drift[Ledger windows and active baseline]
    API --> Cases[Investigation and review history]
    Training --> Registry[MLflow tracking and registry]
    Training --> Candidate[Versioned challenger]
    Candidate --> Approval[Administrator promotion]
    Approval --> Inference
```

A signed session identifies the database account on each protected call. Analysts see their transactions and datasets. The scoring service applies the active preprocessor and estimator, computes an explanation and persists the result. Governance and confirmed case outcomes use separate state from model predictions. Scoring is synchronous HTTP.
