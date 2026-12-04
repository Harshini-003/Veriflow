"""Automated and manual retraining pipeline orchestrator."""

from __future__ import annotations

from typing import Any
from sqlalchemy.orm import Session

from app.ml.predictor import get_predictor
from app.ml.train_compare import train_and_evaluate


def execute_retraining_pipeline(
    db: Session | None = None,
    trigger_reason: str = "manual_ui_trigger",
    n_samples: int = 15000,
    seed: int = 42,
    promoted_by: str = "system",
) -> dict[str, Any]:
    """Train and record a challenger release for later approval."""
    predictor = get_predictor()
    prev_version = predictor.ensure_loaded()["model_version"]

    summary = train_and_evaluate(
        n_samples=n_samples,
        seed=seed,
        trigger_reason=trigger_reason,
        activate_if_missing=False,
    )
    champion_metrics = summary["models"][0]

    if db is not None:
        from app.db.repository import record_model_version

        record_model_version(
            db=db,
            version=summary["champion_version"],
            model_key=summary["champion_key"],
            display_name=summary["champion_name"],
            mlflow_run_id=summary["champion_run_id"],
            metrics=champion_metrics,
            trigger_reason=f"challenger: {trigger_reason}"[:128],
            promoted_by=promoted_by,
            is_active=False,
        )

    return {
        "status": "COMPLETED",
        "previous_version": prev_version,
        "new_version": summary["champion_version"],
        "champion_key": summary["champion_key"],
        "champion_model": summary["champion_name"],
        "metrics": {
            "pr_auc": champion_metrics["pr_auc"],
            "roc_auc": champion_metrics["roc_auc"],
            "f1": champion_metrics["f1"],
        },
        "trigger_reason": trigger_reason,
        "activation_status": "AWAITING_APPROVAL",
        "release_id": summary["release_id"],
    }
