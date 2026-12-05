"""Centralized Pydantic v2 configuration for Veriflow backend."""

from __future__ import annotations

import os
import secrets
from typing import Literal
from pydantic import Field, model_validator
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")
os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")

# backend/app/core/config.py -> repo root Veriflow/
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_name: str = "Veriflow"
    app_env: Literal["development", "test", "demo", "production"] = "development"
    demo_enabled: bool = False
    bootstrap_admin_email: str | None = None
    bootstrap_admin_password: str | None = Field(default=None, repr=False)
    log_level: str = "INFO"

    # Paths
    root_dir: Path = ROOT_DIR
    backend_dir: Path = BACKEND_DIR
    data_raw_dir: Path = ROOT_DIR / "data" / "raw"
    data_processed_dir: Path = ROOT_DIR / "data" / "processed"
    models_dir: Path = ROOT_DIR / "models"
    candidates_dir: Path = ROOT_DIR / "models" / "candidates"
    mlruns_dir: Path = ROOT_DIR / "mlruns"

    # Local defaults are SQLite. Production must supply a MySQL URL.
    database_url: str | None = Field(default=None, repr=False)
    sqlite_fallback_path: Path = ROOT_DIR / "data" / "veriflow.db"

    # JWT Security
    jwt_secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(48), repr=False)
    jwt_algorithm: Literal["HS256"] = "HS256"
    jwt_expire_minutes: int = Field(default=60, ge=5, le=720)

    @model_validator(mode="after")
    def validate_auth_settings(self) -> "Settings":
        if self.app_env == "production" and (
            "jwt_secret_key" not in self.model_fields_set or len(self.jwt_secret_key) < 32
        ):
            raise ValueError("Production requires an explicit signing key of at least 32 characters.")
        if self.app_env == "production" and (
            not self.database_url or not self.database_url.startswith("mysql+pymysql://")
        ):
            raise ValueError("Production requires a mysql+pymysql DATABASE_URL.")
        if "*" in self.cors_origin_list:
            raise ValueError("Configure explicit browser origins.")
        if bool(self.bootstrap_admin_email) != bool(self.bootstrap_admin_password):
            raise ValueError("Set both Admin provisioning settings together.")
        if self.bootstrap_admin_password and not 16 <= len(self.bootstrap_admin_password.encode("utf-8")) <= 72:
            raise ValueError("Admin password must be 16 to 72 UTF-8 bytes.")
        if self.demo_enabled and (self.app_env != "demo" or self.bootstrap_admin_email):
            raise ValueError("Demo authentication requires the isolated demo profile without Admin provisioning.")
        return self

    # MLflow
    mlflow_tracking_uri: str = str(ROOT_DIR / "mlruns")
    mlflow_experiment_name: str = "veriflow-fraud-detection"
    mlflow_registered_model_name: str = "veriflow-fraud-champion"

    # CORS & Server
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"

    # Default Risk & Drift Thresholds
    risk_medium_threshold: float = 40.0
    risk_high_threshold: float = 70.0
    psi_moderate_threshold: float = 0.10
    psi_critical_threshold: float = 0.25
    ks_alpha: float = 0.05

    def ensure_directories(self) -> None:
        """Create required data, model, candidate, and MLflow directories."""
        for directory in (
            self.data_raw_dir,
            self.data_processed_dir,
            self.models_dir,
            self.candidates_dir,
            self.mlruns_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    @property
    def mlflow_uri(self) -> str:
        """Return a valid MLflow tracking URI (local file URI on Windows/POSIX)."""
        raw = self.mlflow_tracking_uri
        if raw.startswith(("http://", "https://", "sqlite:///", "file:///")):
            return raw
        path = Path(raw)
        if not path.is_absolute():
            path = (self.root_dir / path).resolve()
        return path.as_uri()

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings and ensure workspace directories exist."""
    settings = Settings()
    settings.ensure_directories()
    return settings
