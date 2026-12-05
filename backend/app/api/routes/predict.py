"""Real-time fraud prediction routes."""

from __future__ import annotations
from time import perf_counter

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas import PredictionResponse, TransactionRequest
from app.core.security import get_current_user
from app.db.connection import get_db
from app.db.models import User
from app.db.repository import get_or_create_settings, log_transaction_prediction
from app.ml.predictor import get_predictor


router = APIRouter(prefix="/api/predict", tags=["Inference"])


@router.post("", response_model=PredictionResponse)
def score_transaction(
    payload: TransactionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PredictionResponse:
    """Score a transaction in real time, compute SHAP drivers, and persist to audit ledger."""
    cfg = get_or_create_settings(db)
    payload_dict = payload.model_dump()
    started = perf_counter()
    result = get_predictor().score_transaction(
        payload_dict,
        medium_threshold=cfg.medium_threshold,
        high_threshold=cfg.high_threshold,
    )
    log_transaction_prediction(db, payload_dict, result, analyst_id=current_user.id,
                               scoring_ms=(perf_counter() - started) * 1000)
    return PredictionResponse(**result)


@router.post("/preview", response_model=PredictionResponse)
def preview_landing_transaction(
    payload: TransactionRequest,
    db: Session = Depends(get_db),
) -> PredictionResponse:
    """Stateless live preview for Landing Page demonstration (does not mutate audit ledger)."""
    cfg = get_or_create_settings(db)
    result = get_predictor().score_transaction(
        payload.model_dump(),
        medium_threshold=cfg.medium_threshold,
        high_threshold=cfg.high_threshold,
    )
    return PredictionResponse(**result)
