"""SQLAlchemy 2.0 ORM models for Veriflow."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now() -> datetime:
    """Return timezone-naive UTC timestamp compatible with MySQL DATETIME and SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    """Base declarative class."""


class User(Base):
    """Authenticated Veriflow platform user (Admin or Risk Analyst)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="Risk Analyst", nullable=False)
    api_key: Mapped[str] = mapped_column(String(64), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)


class TransactionAudit(Base):
    """Scored financial transaction with full JSON snapshot and SHAP drivers."""

    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transaction_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, index=True, nullable=False)

    amount: Mapped[float] = mapped_column(Float, nullable=False)
    merchant_category: Mapped[str] = mapped_column(String(64), nullable=False)
    device_type: Mapped[str] = mapped_column(String(64), nullable=False)
    card_present: Mapped[bool] = mapped_column(Boolean, nullable=False)
    country_mismatch: Mapped[bool] = mapped_column(Boolean, nullable=False)
    hour_of_day: Mapped[int] = mapped_column(Integer, nullable=False)
    tx_count_1h: Mapped[int] = mapped_column(Integer, nullable=False)
    tx_count_24h: Mapped[int] = mapped_column(Integer, nullable=False)
    distance_from_home_km: Mapped[float] = mapped_column(Float, nullable=False)
    account_age_days: Mapped[int] = mapped_column(Integer, nullable=False)

    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    fraud_probability: Mapped[float] = mapped_column(Float, nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, index=True, nullable=False)
    decision: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    risk_tier: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    model_key: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    shap_drivers_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    plain_english_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    analyst_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class ModelVersion(Base):
    """Production model version & promotion audit trail."""

    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    model_key: Mapped[str] = mapped_column(String(64), nullable=False)
    display_name: Mapped[str] = mapped_column(String(64), nullable=False)
    mlflow_run_id: Mapped[str] = mapped_column(String(64), nullable=False)
    roc_auc: Mapped[float] = mapped_column(Float, nullable=False)
    pr_auc: Mapped[float] = mapped_column(Float, nullable=False)
    f1: Mapped[float] = mapped_column(Float, nullable=False)
    precision_score: Mapped[float] = mapped_column(Float, nullable=False)
    recall_score: Mapped[float] = mapped_column(Float, nullable=False)
    trigger_reason: Mapped[str] = mapped_column(String(128), nullable=False)
    promoted_by: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, index=True, nullable=False)


class DriftReport(Base):
    """PSI & KS statistical drift evaluation history."""

    __tablename__ = "drift_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, index=True, nullable=False)
    sample_size: Mapped[int] = mapped_column(Integer, nullable=False)
    overall_psi: Mapped[float] = mapped_column(Float, nullable=False)
    max_psi: Mapped[float] = mapped_column(Float, nullable=False)
    max_psi_feature: Mapped[str] = mapped_column(String(64), nullable=False)
    drift_detected: Mapped[bool] = mapped_column(Boolean, nullable=False)
    status_level: Mapped[str] = mapped_column(String(24), nullable=False)
    feature_metrics_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)


class SystemSetting(Base):
    """Dynamic operational risk and drift thresholds."""

    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    medium_threshold: Mapped[float] = mapped_column(Float, default=40.0, nullable=False)
    high_threshold: Mapped[float] = mapped_column(Float, default=70.0, nullable=False)
    psi_moderate_threshold: Mapped[float] = mapped_column(Float, default=0.10, nullable=False)
    psi_critical_threshold: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)


class DatasetBatch(Base):
    """Uploaded CSV dataset analysis batch summary."""

    __tablename__ = "dataset_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    execution_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    flagged_count: Mapped[int] = mapped_column(Integer, nullable=False)
    avg_risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    max_risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    max_risk_amount: Mapped[float] = mapped_column(Float, nullable=False)
    model_used: Mapped[str] = mapped_column(String(128), nullable=False)
    target_column: Mapped[str | None] = mapped_column(String(64), nullable=True)
    schema_profile_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    metrics_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    global_shap_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    histogram_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    scored_csv_path: Mapped[str] = mapped_column(String(512), nullable=False)
    analyst_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, index=True, nullable=False)


class DatasetBatchRow(Base):
    """Individual scored or flagged row from an uploaded CSV batch."""

    __tablename__ = "dataset_batch_rows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    row_index: Mapped[int] = mapped_column(Integer, nullable=False)
    row_identifier: Mapped[str] = mapped_column(String(128), nullable=False)
    amount_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    risk_score: Mapped[float] = mapped_column(Float, index=True, nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    risk_tier: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    row_payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    shap_drivers_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    plain_english_explanation: Mapped[str] = mapped_column(Text, nullable=False)


class InvestigationCase(Base):
    __tablename__ = "investigation_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    transaction_row_id: Mapped[int] = mapped_column(ForeignKey("transactions.id"), unique=True)
    assignee_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(24), default="OPEN")
    priority: Mapped[str] = mapped_column(String(16), default="NORMAL")
    outcome: Mapped[str | None] = mapped_column(String(24), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, onupdate=utc_now)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action: Mapped[str] = mapped_column(String(48), index=True)
    resource: Mapped[str] = mapped_column(String(48))
    resource_id: Mapped[str] = mapped_column(String(128), index=True)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, index=True)
