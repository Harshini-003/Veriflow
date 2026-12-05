"""Repository layer for users, transactions, KPIs, model versions, drift reports, and settings."""

from __future__ import annotations

from typing import Any
from sqlalchemy import desc, func, or_, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import (
    AuditEvent,
    DatasetBatch,
    DatasetBatchRow,
    DriftReport,
    ModelVersion,
    SystemSetting,
    TransactionAudit,
    User,
    utc_now,
)


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower().strip()))


def create_user(
    db: Session,
    full_name: str,
    email: str,
    hashed_password: str,
    role: str,
    api_key: str,
) -> User:
    user = User(
        full_name=full_name.strip(),
        email=email.lower().strip(),
        hashed_password=hashed_password,
        role=role,
        api_key=api_key,
    )
    db.add(user)
    db.flush()
    db.add(AuditEvent(actor_id=user.id, action="user.created", resource="user", resource_id=str(user.id)))
    db.commit()
    db.refresh(user)
    return user


def get_or_create_settings(db: Session) -> SystemSetting:
    row = db.scalar(select(SystemSetting).where(SystemSetting.id == 1))
    if row is None:
        cfg = get_settings()
        row = SystemSetting(
            id=1,
            medium_threshold=cfg.risk_medium_threshold,
            high_threshold=cfg.risk_high_threshold,
            psi_moderate_threshold=cfg.psi_moderate_threshold,
            psi_critical_threshold=cfg.psi_critical_threshold,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def update_system_settings(
    db: Session,
    medium_threshold: float,
    high_threshold: float,
    psi_moderate_threshold: float,
    psi_critical_threshold: float,
    actor_id: int,
) -> SystemSetting:
    row = get_or_create_settings(db)
    row.medium_threshold = medium_threshold
    row.high_threshold = high_threshold
    row.psi_moderate_threshold = psi_moderate_threshold
    row.psi_critical_threshold = psi_critical_threshold
    row.updated_at = utc_now()
    db.add(AuditEvent(actor_id=actor_id, action="policy.updated", resource="settings",
                      resource_id=str(row.id), details={
                          "medium_threshold": medium_threshold,
                          "high_threshold": high_threshold,
                          "psi_moderate_threshold": psi_moderate_threshold,
                          "psi_critical_threshold": psi_critical_threshold,
                      }))
    db.commit()
    db.refresh(row)
    return row


def log_transaction_prediction(
    db: Session,
    payload: dict[str, Any],
    prediction: dict[str, Any],
    analyst_id: int | None = None,
    scoring_ms: float | None = None,
) -> TransactionAudit:
    rec = TransactionAudit(
        transaction_id=str(prediction["transaction_id"]),
        amount=float(payload["amount"]),
        merchant_category=str(payload["merchant_category"]),
        device_type=str(payload["device_type"]),
        card_present=bool(int(payload["card_present"])),
        country_mismatch=bool(int(payload["country_mismatch"])),
        hour_of_day=int(payload["hour_of_day"]),
        tx_count_1h=int(payload["tx_count_1h"]),
        tx_count_24h=int(payload["tx_count_24h"]),
        distance_from_home_km=float(payload["distance_from_home_km"]),
        account_age_days=int(payload["account_age_days"]),
        payload_json=payload,
        fraud_probability=float(prediction["fraud_probability"]),
        risk_score=float(prediction["risk_score"]),
        decision=str(prediction["decision"]),
        risk_tier=str(prediction["risk_tier"]),
        model_key=str(prediction["model_key"]),
        model_version=str(prediction["model_version"]),
        shap_drivers_json=prediction["top_drivers"],
        plain_english_explanation=str(prediction["plain_english_explanation"]),
        analyst_id=analyst_id,
    )
    db.add(rec)
    db.flush()
    db.add(AuditEvent(actor_id=analyst_id, action="prediction.recorded", resource="transaction",
                      resource_id=str(rec.id), details={} if scoring_ms is None else {"scoring_ms": scoring_ms}))
    db.commit()
    db.refresh(rec)
    return rec


def get_dashboard_kpis(db: Session, analyst_id: int) -> dict[str, Any]:
    owner = TransactionAudit.analyst_id == analyst_id
    total_scanned = int(db.scalar(select(func.count(TransactionAudit.id)).where(owner)) or 0)
    fraud_blocked = int(
        db.scalar(select(func.count(TransactionAudit.id)).where(owner, TransactionAudit.decision == "BLOCK")) or 0
    )
    review_count = int(
        db.scalar(select(func.count(TransactionAudit.id)).where(owner, TransactionAudit.decision == "REVIEW")) or 0
    )
    flagged_amount = float(
        db.scalar(
            select(func.coalesce(func.sum(TransactionAudit.amount), 0.0)).where(
                owner, TransactionAudit.decision == "BLOCK"
            )
        )
        or 0.0
    )
    avg_score = float(db.scalar(select(func.avg(TransactionAudit.risk_score)).where(owner)) or 0.0)
    block_rate = (fraud_blocked / total_scanned * 100.0) if total_scanned > 0 else 0.0
    average_scoring_ms = db.scalar(select(func.avg(AuditEvent.details["scoring_ms"].as_float())).where(
        AuditEvent.actor_id == analyst_id, AuditEvent.action == "prediction.recorded"
    ))

    return {
        "total_scanned": total_scanned,
        "fraud_blocked": fraud_blocked,
        "review_count": review_count,
        "flagged_amount_usd": round(flagged_amount, 2),
        "avg_risk_score": round(avg_score, 2),
        "block_rate_pct": round(block_rate, 2),
        "average_scoring_ms": round(float(average_scoring_ms), 1) if average_scoring_ms is not None else None,
    }


def query_transactions(
    db: Session,
    analyst_id: int,
    decision: str | None = None,
    min_score: float | None = None,
    max_score: float | None = None,
    merchant_category: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[TransactionAudit], int]:
    stmt = select(TransactionAudit)
    count_stmt = select(func.count(TransactionAudit.id))

    filters = [TransactionAudit.analyst_id == analyst_id]
    if decision and decision.upper() != "ALL":
        filters.append(TransactionAudit.decision == decision.upper())
    if min_score is not None:
        filters.append(TransactionAudit.risk_score >= min_score)
    if max_score is not None:
        filters.append(TransactionAudit.risk_score <= max_score)
    if merchant_category and merchant_category.lower() != "all":
        filters.append(TransactionAudit.merchant_category == merchant_category.lower())
    if search:
        pat = f"%{search.strip()}%"
        filters.append(
            or_(
                TransactionAudit.transaction_id.ilike(pat),
                TransactionAudit.merchant_category.ilike(pat),
                TransactionAudit.plain_english_explanation.ilike(pat),
            )
        )

    for flt in filters:
        stmt = stmt.where(flt)
        count_stmt = count_stmt.where(flt)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(desc(TransactionAudit.created_at), desc(TransactionAudit.id))
            .offset(offset)
            .limit(limit)
        ).all()
    )
    return rows, total


def record_model_version(
    db: Session,
    version: str,
    model_key: str,
    display_name: str,
    mlflow_run_id: str,
    metrics: dict[str, Any],
    trigger_reason: str,
    promoted_by: str,
    is_active: bool = True,
    actor_id: int | None = None,
    audit_action: str | None = None,
) -> ModelVersion:
    if is_active:
        db.execute(update(ModelVersion).where(ModelVersion.is_active.is_(True)).values(is_active=False))
    rec = ModelVersion(
        version=version,
        model_key=model_key,
        display_name=display_name,
        mlflow_run_id=mlflow_run_id,
        roc_auc=float(metrics.get("roc_auc", 0.0)),
        pr_auc=float(metrics.get("pr_auc", 0.0)),
        f1=float(metrics.get("f1", 0.0)),
        precision_score=float(metrics.get("precision", 0.0)),
        recall_score=float(metrics.get("recall", 0.0)),
        trigger_reason=trigger_reason,
        promoted_by=promoted_by,
        is_active=is_active,
    )
    db.add(rec)
    if audit_action:
        db.add(AuditEvent(actor_id=actor_id, action=audit_action, resource="model",
                          resource_id=version, details={"model_key": model_key}))
    db.commit()
    db.refresh(rec)
    return rec


def list_model_versions(db: Session, limit: int = 20) -> list[ModelVersion]:
    return list(
        db.scalars(select(ModelVersion).order_by(desc(ModelVersion.created_at), desc(ModelVersion.id)).limit(limit)).all()
    )


def save_drift_report(db: Session, report: dict[str, Any]) -> DriftReport:
    rec = DriftReport(
        sample_size=int(report["sample_size"]),
        overall_psi=float(report["overall_psi"]),
        max_psi=float(report["max_psi"]),
        max_psi_feature=str(report["max_psi_feature"]),
        drift_detected=bool(report["drift_detected"]),
        status_level=str(report["status_level"]),
        feature_metrics_json=report["features"],
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def list_drift_reports(db: Session, limit: int = 12) -> list[DriftReport]:
    return list(
        db.scalars(select(DriftReport).order_by(desc(DriftReport.checked_at), desc(DriftReport.id)).limit(limit)).all()
    )


def save_dataset_batch(
    db: Session,
    batch_summary: dict[str, Any],
    row_records: list[dict[str, Any]],
    analyst_id: int | None = None,
) -> DatasetBatch:
    """Persist an uploaded CSV batch summary and its scored rows."""
    batch = DatasetBatch(
        batch_id=str(batch_summary["batch_id"]),
        filename=str(batch_summary["filename"]),
        execution_mode=str(batch_summary["execution_mode"]),
        row_count=int(batch_summary["row_count"]),
        flagged_count=int(batch_summary["flagged_count"]),
        avg_risk_score=float(batch_summary["avg_risk_score"]),
        max_risk_score=float(batch_summary["max_risk_score"]),
        max_risk_amount=float(batch_summary["max_risk_amount"]),
        model_used=str(batch_summary["model_used"]),
        target_column=batch_summary.get("target_column"),
        schema_profile_json=batch_summary["schema_profile"],
        metrics_json=batch_summary.get("metrics"),
        global_shap_json=batch_summary["global_drivers"],
        histogram_json=batch_summary["histogram"],
        scored_csv_path=str(batch_summary["scored_csv_path"]),
        analyst_id=analyst_id,
    )
    db.add(batch)
    db.flush()

    # Persist up to 500 highest-priority scored rows in DB (full CSV is stored on disk for export)
    for row in row_records[:500]:
        db.add(
            DatasetBatchRow(
                batch_id=batch.batch_id,
                row_index=int(row["row_index"]),
                row_identifier=str(row["row_identifier"]),
                amount_value=row.get("amount_value"),
                risk_score=float(row["risk_score"]),
                decision=str(row["decision"]),
                risk_tier=str(row["risk_tier"]),
                row_payload_json=row["row_payload"],
                shap_drivers_json=row["top_drivers"],
                plain_english_explanation=str(row["plain_english_explanation"]),
            )
        )
    db.add(AuditEvent(actor_id=analyst_id, action="dataset.analyzed", resource="dataset",
                      resource_id=batch.batch_id))
    db.commit()
    db.refresh(batch)
    return batch


def get_dataset_batch(db: Session, batch_id: str, analyst_id: int) -> DatasetBatch | None:
    return db.scalar(select(DatasetBatch).where(DatasetBatch.batch_id == batch_id, DatasetBatch.analyst_id == analyst_id))


def list_dataset_batches(db: Session, analyst_id: int, limit: int = 20) -> list[DatasetBatch]:
    return list(
        db.scalars(
            select(DatasetBatch)
            .where(DatasetBatch.analyst_id == analyst_id)
            .order_by(desc(DatasetBatch.created_at), desc(DatasetBatch.id))
            .limit(limit)
        ).all()
    )


def query_dataset_batch_rows(
    db: Session,
    batch_id: str,
    risk_tier: str | None = None,
    search: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[DatasetBatchRow], int]:
    stmt = select(DatasetBatchRow).where(DatasetBatchRow.batch_id == batch_id)
    count_stmt = select(func.count(DatasetBatchRow.id)).where(DatasetBatchRow.batch_id == batch_id)

    if risk_tier and risk_tier.upper() != "ALL":
        stmt = stmt.where(DatasetBatchRow.risk_tier == risk_tier.upper())
        count_stmt = count_stmt.where(DatasetBatchRow.risk_tier == risk_tier.upper())
    if search:
        pat = f"%{search.strip()}%"
        flt = or_(
            DatasetBatchRow.row_identifier.ilike(pat),
            DatasetBatchRow.plain_english_explanation.ilike(pat),
        )
        stmt = stmt.where(flt)
        count_stmt = count_stmt.where(flt)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(
        db.scalars(
            stmt.order_by(desc(DatasetBatchRow.risk_score), DatasetBatchRow.row_index)
            .offset(offset)
            .limit(limit)
        ).all()
    )
    return rows, total
