"""Data drift monitoring (PSI / KS) and retraining trigger routes."""

from __future__ import annotations

from datetime import timedelta
from typing import Any, Literal
import pandas as pd
from sqlalchemy import select
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.schemas import RetrainRequest
from app.core.security import get_current_user, require_admin
from app.db.connection import get_db
from app.db.models import InvestigationCase, TransactionAudit, User, utc_now
from app.db.repository import get_or_create_settings, list_drift_reports, save_drift_report
from app.ml.drift_detector import evaluate_drift
from app.ml.predictor import get_predictor
from app.ml.retrain import execute_retraining_pipeline


router = APIRouter(prefix="/api/monitoring", tags=["Drift & MLOps"])


@router.get("/drift")
def get_drift_status(
    simulate_shift: Literal["none", "moderate", "severe"] = Query(default="none"),
    persist: bool = Query(default=False),
    window_hours: int = Query(default=168, ge=1, le=720),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Evaluate PSI & KS statistical drift against training baseline distributions."""
    cfg = get_or_create_settings(db)
    checked_at = utc_now()
    window_start = checked_at - timedelta(hours=window_hours)
    observations = None
    performance = {"status": "UNAVAILABLE", "reviewed_sample_size": 0}
    score_distribution: dict[str, int] = {}
    if simulate_shift == "none":
        query = select(TransactionAudit).where(
            TransactionAudit.created_at >= window_start,
            ~TransactionAudit.transaction_id.startswith("TXN-BOOT-"),
            ~TransactionAudit.transaction_id.startswith("TXN-SEED-"),
        )
        if _current_user.role != "Admin":
            query = query.where(TransactionAudit.analyst_id == _current_user.id)
        rows = list(db.scalars(query.order_by(TransactionAudit.created_at.desc()).limit(2000)))
        observations = pd.DataFrame([row.payload_json for row in rows])
        for row in rows:
            score_distribution[row.risk_tier] = score_distribution.get(row.risk_tier, 0) + 1
        row_ids = [row.id for row in rows]
        if row_ids:
            cases = select(InvestigationCase.transaction_row_id, InvestigationCase.outcome).where(
                InvestigationCase.transaction_row_id.in_(row_ids),
                InvestigationCase.status == "RESOLVED",
                InvestigationCase.outcome.is_not(None),
            )
            if _current_user.role != "Admin":
                cases = cases.where(InvestigationCase.assignee_id == _current_user.id)
            outcomes = dict(db.execute(cases).all())
            performance["reviewed_sample_size"] = len(outcomes)
    try:
        report = evaluate_drift(
            current_df=observations,
            baseline_path=get_predictor().get_baseline_path(),
            simulate_shift=simulate_shift,
            moderate_threshold=cfg.psi_moderate_threshold,
            critical_threshold=cfg.psi_critical_threshold,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Training reference statistics are unavailable.") from exc

    if persist and observations is not None and _current_user.role == "Admin" and report["features"]:
        save_drift_report(db, report)

    report["source"] = "observed" if observations is not None else "simulation"
    report["checked_at"] = checked_at.isoformat() + "Z"
    report["window_start"] = window_start.isoformat() + "Z" if observations is not None else None
    report["performance_status"] = performance["status"]
    report["reviewed_sample_size"] = performance["reviewed_sample_size"]
    report["risk_tier_distribution"] = score_distribution
    report["prediction_drift_status"] = "UNAVAILABLE"
    report["recommendation"] = (
        "Collect more scored observations." if report["status_level"] == "INSUFFICIENT_DATA"
        else "Review data quality and evaluate a challenger." if report["drift_detected"]
        else "Continue monitoring incoming observations."
    )
    report["history"] = [
        {
            "id": r.id,
            "checked_at": r.checked_at.isoformat(),
            "overall_psi": r.overall_psi,
            "max_psi": r.max_psi,
            "max_psi_feature": r.max_psi_feature,
            "status_level": r.status_level,
            "drift_detected": r.drift_detected,
        }
        for r in (list_drift_reports(db, limit=12) if _current_user.role == "Admin" and observations is not None else [])
    ]
    return report


@router.post("/retrain")
def trigger_retraining(
    payload: RetrainRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> dict[str, Any]:
    """Execute 4-model MLflow retraining pipeline and stage candidates for review."""
    req = payload or RetrainRequest()
    return execute_retraining_pipeline(
        db=db,
        trigger_reason=req.trigger_reason,
        n_samples=req.n_samples,
        seed=req.seed,
        promoted_by=current_user.full_name,
    )
