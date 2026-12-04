"""Audit ledger, KPI aggregation, CSV export, and system settings routes."""

from __future__ import annotations

import csv
import io
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.schemas import SettingsUpdateRequest
from app.core.security import get_current_user, require_admin
from app.core.csv_safety import spreadsheet_safe
from app.core.config import get_settings
from app.db.connection import get_active_backend, get_db
from app.db.models import User
from app.db.repository import (
    get_dashboard_kpis,
    get_or_create_settings,
    log_transaction_prediction,
    query_transactions,
    update_system_settings,
)
from app.ml.data_pipeline import generate_synthetic_transactions
from app.ml.predictor import get_predictor


router = APIRouter(prefix="/api", tags=["Ledger & Settings"])


@router.get("/transactions")
def list_transactions(
    decision: str | None = Query(default=None),
    min_score: float | None = Query(default=None, ge=0.0, le=100.0),
    max_score: float | None = Query(default=None, ge=0.0, le=100.0),
    merchant_category: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Searchable, filterable, paginated transaction audit ledger + KPI cards."""
    rows, total = query_transactions(
        db=db,
        analyst_id=current_user.id,
        decision=decision,
        min_score=min_score,
        max_score=max_score,
        merchant_category=merchant_category,
        search=search,
        limit=limit,
        offset=offset,
    )
    kpis = get_dashboard_kpis(db, current_user.id)
    info = get_predictor().get_model_info()
    kpis["precision"] = info["metrics"].get("precision", 0.0)
    kpis["recall"] = info["metrics"].get("recall", 0.0)
    kpis["active_model"] = info["champion_name"]
    kpis["active_version"] = info["champion_version"]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "kpis": kpis,
        "items": [
            {
                "id": r.id,
                "transaction_id": r.transaction_id,
                "created_at": r.created_at.isoformat(),
                "amount": r.amount,
                "merchant_category": r.merchant_category,
                "device_type": r.device_type,
                "card_present": r.card_present,
                "country_mismatch": r.country_mismatch,
                "hour_of_day": r.hour_of_day,
                "tx_count_1h": r.tx_count_1h,
                "tx_count_24h": r.tx_count_24h,
                "distance_from_home_km": r.distance_from_home_km,
                "account_age_days": r.account_age_days,
                "payload_json": r.payload_json,
                "fraud_probability": r.fraud_probability,
                "risk_score": r.risk_score,
                "decision": r.decision,
                "risk_tier": r.risk_tier,
                "model_key": r.model_key,
                "model_version": r.model_version,
                "shap_drivers": r.shap_drivers_json or [],
                "plain_english_explanation": r.plain_english_explanation,
            }
            for r in rows
        ],
    }


@router.get("/transactions/export.csv")
def export_transactions_csv(
    decision: str | None = Query(default=None),
    merchant_category: str | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StreamingResponse:
    """Export filtered audit ledger rows as downloadable CSV."""
    rows, _ = query_transactions(
        db=db,
        analyst_id=current_user.id,
        decision=decision,
        merchant_category=merchant_category,
        search=search,
        limit=1000,
        offset=0,
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "transaction_id",
            "created_at",
            "amount",
            "merchant_category",
            "device_type",
            "risk_score",
            "fraud_probability",
            "decision",
            "risk_tier",
            "model_version",
            "plain_english_explanation",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                spreadsheet_safe(r.transaction_id),
                r.created_at.isoformat(),
                r.amount,
                r.merchant_category,
                r.device_type,
                r.risk_score,
                r.fraud_probability,
                r.decision,
                r.risk_tier,
                r.model_version,
                r.plain_english_explanation,
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=veriflow_audit_ledger.csv"},
    )


@router.post("/transactions/seed")
def seed_sample_transactions(
    count: int = Query(default=12, ge=1, le=40),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, int]:
    """Score and log a balanced batch of sample transactions into the audit ledger."""
    if get_settings().app_env == "production":
        raise HTTPException(status_code=404, detail="Sample seeding is unavailable.")
    df = generate_synthetic_transactions(n_samples=60, fraud_rate=0.25, seed=2026)
    legit = df[df["is_fraud"] == 0].head(max(1, count - 4))
    fraud = df[df["is_fraud"] == 1].head(4)
    import pandas as pd

    sample = pd.concat([legit, fraud], ignore_index=True)
    predictor = get_predictor()
    cfg = get_or_create_settings(db)
    for idx, row in sample.iterrows():
        payload = {
            "transaction_id": f"TXN-SEED-{1000 + idx}",
            "amount": float(row["amount"]),
            "merchant_category": str(row["merchant_category"]),
            "device_type": str(row["device_type"]),
            "card_present": int(row["card_present"]),
            "country_mismatch": int(row["country_mismatch"]),
            "hour_of_day": int(row["hour_of_day"]),
            "is_weekend": int(row["is_weekend"]),
            "tx_count_1h": int(row["tx_count_1h"]),
            "tx_count_24h": int(row["tx_count_24h"]),
            "distance_from_home_km": float(row["distance_from_home_km"]),
            "account_age_days": int(row["account_age_days"]),
        }
        pred = predictor.score_transaction(
            payload,
            medium_threshold=cfg.medium_threshold,
            high_threshold=cfg.high_threshold,
        )
        log_transaction_prediction(db, payload, pred, analyst_id=current_user.id)
    return {"seeded": len(sample)}


@router.get("/settings")
def get_system_settings(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Return current risk thresholds and database connection status."""
    cfg = get_or_create_settings(db)
    return {
        "medium_threshold": cfg.medium_threshold,
        "high_threshold": cfg.high_threshold,
        "psi_moderate_threshold": cfg.psi_moderate_threshold,
        "psi_critical_threshold": cfg.psi_critical_threshold,
        "database_backend": get_active_backend(),
        "updated_at": cfg.updated_at.isoformat(),
    }


@router.put("/settings")
def save_system_settings(
    payload: SettingsUpdateRequest,
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_admin),
) -> dict[str, Any]:
    """Persist updated Low/Medium/High risk cutoffs and PSI drift thresholds."""
    if payload.medium_threshold >= payload.high_threshold:
        raise HTTPException(
            status_code=422,
            detail="Medium threshold must be strictly lower than High block threshold.",
        )
    if payload.psi_moderate_threshold >= payload.psi_critical_threshold:
        raise HTTPException(
            status_code=422,
            detail="Moderate PSI threshold must be strictly lower than Critical PSI threshold.",
        )
    cfg = update_system_settings(
        db=db,
        medium_threshold=payload.medium_threshold,
        high_threshold=payload.high_threshold,
        psi_moderate_threshold=payload.psi_moderate_threshold,
        psi_critical_threshold=payload.psi_critical_threshold,
        actor_id=_current_user.id,
    )
    return {
        "medium_threshold": cfg.medium_threshold,
        "high_threshold": cfg.high_threshold,
        "psi_moderate_threshold": cfg.psi_moderate_threshold,
        "psi_critical_threshold": cfg.psi_critical_threshold,
        "database_backend": get_active_backend(),
        "updated_at": cfg.updated_at.isoformat(),
    }
