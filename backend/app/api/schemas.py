"""Pydantic v2 request and response schemas for Veriflow API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, EmailStr, Field, field_validator


RoleType = Literal["Admin", "Risk Analyst"]
MerchantCategory = Literal[
    "grocery",
    "retail",
    "dining",
    "travel",
    "electronics",
    "crypto_exchange",
    "digital_goods",
    "utilities",
]
DeviceType = Literal[
    "mobile_ios",
    "mobile_android",
    "web_desktop",
    "pos_terminal",
    "emulator",
]


class SignupRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=12, max_length=72)
    role: Literal["Risk Analyst"] = "Risk Analyst"

    @field_validator("password")
    @classmethod
    def validate_bcrypt_length(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password exceeds bcrypt's 72-byte limit.")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=72)


class DemoLoginRequest(BaseModel):
    role: RoleType = "Risk Analyst"


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class TransactionRequest(BaseModel):
    transaction_id: str = Field(default="TXN-LIVE-001", min_length=1, max_length=64)
    amount: float = Field(..., gt=0.0, le=1000000.0)
    merchant_category: MerchantCategory = "retail"
    device_type: DeviceType = "mobile_ios"
    card_present: int = Field(default=1, ge=0, le=1)
    country_mismatch: int = Field(default=0, ge=0, le=1)
    hour_of_day: int = Field(default=14, ge=0, le=23)
    is_weekend: int = Field(default=0, ge=0, le=1)
    tx_count_1h: int = Field(default=1, ge=1, le=500)
    tx_count_24h: int = Field(default=2, ge=1, le=2000)
    distance_from_home_km: float = Field(default=5.0, ge=0.0, le=25000.0)
    account_age_days: int = Field(default=720, ge=0, le=20000)


class ShapDriver(BaseModel):
    feature: str
    label: str
    shap_value: float
    direction: Literal["increases_risk", "decreases_risk"]
    feature_value: Any


class PredictionResponse(BaseModel):
    transaction_id: str
    fraud_probability: float
    anomaly_score: float | None = None
    score_kind: Literal["normalized_anomaly", "uncalibrated_probability"]
    risk_score: float
    decision: Literal["APPROVE", "REVIEW", "BLOCK"]
    risk_tier: Literal["LOW", "MEDIUM", "HIGH"]
    is_blocked: bool
    model_name: str
    model_key: str
    model_version: str
    base_value: float
    model_output: float
    explanation_space: Literal["probability", "log_odds", "raw_anomaly_score"]
    omitted_contribution: float
    top_drivers: list[ShapDriver]
    plain_english_explanation: str


class PromoteModelRequest(BaseModel):
    model_key: Literal["logistic_regression", "random_forest", "xgboost", "isolation_forest"]


class RetrainRequest(BaseModel):
    trigger_reason: str = Field(default="manual_dashboard_trigger", max_length=128)
    n_samples: int = Field(default=15000, ge=500, le=50000)
    seed: int = Field(default=42, ge=1)


class SettingsUpdateRequest(BaseModel):
    medium_threshold: float = Field(..., ge=5.0, le=85.0)
    high_threshold: float = Field(..., ge=15.0, le=99.0)
    psi_moderate_threshold: float = Field(default=0.10, ge=0.01, le=0.5)
    psi_critical_threshold: float = Field(default=0.25, ge=0.05, le=1.0)


class HealthResponse(BaseModel):
    status: str
    app_name: str
    database_backend: str
    model_loaded: bool
    active_model: str
    active_model_version: str
