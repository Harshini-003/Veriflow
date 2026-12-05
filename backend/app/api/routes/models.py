"""Model arena benchmark & Admin promotion routes."""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.schemas import PromoteModelRequest
from app.core.security import get_current_user, require_admin
from app.db.connection import get_db
from app.db.models import User
from app.db.repository import list_model_versions, record_model_version
from app.ml.predictor import get_predictor


router = APIRouter(prefix="/api/models", tags=["Model Arena"])


@router.get("")
def get_models_arena(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Return champion model, 4-model MLflow comparison curves, global SHAP, and version history."""
    return _with_version_history(db, get_predictor().get_model_info())


def _with_version_history(db: Session, info: dict[str, Any]) -> dict[str, Any]:
    versions = list_model_versions(db, limit=20)
    info["version_history"] = [
        {
            "id": v.id,
            "version": v.version,
            "model_key": v.model_key,
            "display_name": v.display_name,
            "mlflow_run_id": v.mlflow_run_id,
            "roc_auc": v.roc_auc,
            "pr_auc": v.pr_auc,
            "f1": v.f1,
            "precision_score": v.precision_score,
            "recall_score": v.recall_score,
            "trigger_reason": v.trigger_reason,
            "promoted_by": v.promoted_by,
            "is_active": v.is_active,
            "created_at": v.created_at.isoformat(),
        }
        for v in versions
    ]
    return info


@router.post("/promote")
def promote_model_to_production(
    payload: PromoteModelRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
) -> dict[str, Any]:
    """Promote a benchmarked candidate model to active production (Admin RBAC only)."""
    try:
        updated = get_predictor().promote_model(payload.model_key)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    record_model_version(
        db=db,
        version=updated["champion_version"],
        model_key=updated["champion_key"],
        display_name=updated["champion_name"],
        mlflow_run_id=updated["champion_run_id"],
        metrics=updated["metrics"],
        trigger_reason=f"manual_admin_promotion ({payload.model_key})",
        promoted_by=admin_user.full_name,
        actor_id=admin_user.id,
        audit_action="model.promoted",
    )
    return _with_version_history(db, updated)


@router.post("/rollback")
def rollback_active_model(
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
) -> dict[str, Any]:
    """Restore the previous active bundle, including its fitted preprocessor."""
    try:
        updated = get_predictor().rollback_model()
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=409, detail="A previous active model is unavailable.") from exc

    record_model_version(
        db=db,
        version=updated["champion_version"],
        model_key=updated["champion_key"],
        display_name=updated["champion_name"],
        mlflow_run_id=updated["champion_run_id"],
        metrics=updated["metrics"],
        trigger_reason="manual_admin_rollback",
        promoted_by=admin_user.full_name,
        actor_id=admin_user.id,
        audit_action="model.rolled_back",
    )
    return _with_version_history(db, updated)
