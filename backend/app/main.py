"""Veriflow FastAPI main application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
import logging
from time import perf_counter
from uuid import uuid4
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.routes import auth, cases, datasets, models, monitoring, predict, transactions
from app.api.schemas import HealthResponse
from app.core.config import get_settings
from app.core.request_limits import check_request_limit
from app.core.security import DEMO_ACCOUNT_DOMAIN, LEGACY_DEMO_EMAILS, generate_api_key, hash_password
from app.db.connection import get_active_backend, get_session_local, init_engine
from app.db.repository import (
    create_user,
    get_or_create_settings,
    get_user_by_email,
    list_model_versions,
    record_model_version,
)
from app.ml.predictor import get_predictor

logger = logging.getLogger("uvicorn.error")


def _bootstrap_initial_state() -> None:
    """Initialize baseline state and provision an explicitly configured administrator."""
    settings = get_settings()
    info = get_predictor().get_model_info()
    with get_session_local()() as db:
        get_or_create_settings(db)
        if settings.bootstrap_admin_email and settings.bootstrap_admin_password:
            from email_validator import validate_email

            email = validate_email(settings.bootstrap_admin_email, check_deliverability=False).normalized.lower()
            if email in LEGACY_DEMO_EMAILS or email.endswith(f"@{DEMO_ACCOUNT_DOMAIN}"):
                raise RuntimeError("The configured administrator address is reserved.")
            existing = get_user_by_email(db, email)
            if existing is None:
                create_user(
                    db=db, full_name="Veriflow Administrator", email=email,
                    hashed_password=hash_password(settings.bootstrap_admin_password),
                    role="Admin", api_key=generate_api_key(),
                )
            elif existing.role != "Admin":
                raise RuntimeError("Admin provisioning cannot elevate an existing account.")
        if not list_model_versions(db, limit=1):
            record_model_version(
                db=db,
                version=info["champion_version"],
                model_key=info["champion_key"],
                display_name=info["champion_name"],
                mlflow_run_id=info["champion_run_id"],
                metrics=info["metrics"],
                trigger_reason="initial_bootstrap",
                promoted_by="system",
            )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.ensure_directories()
    init_engine()
    get_predictor().ensure_loaded()
    _bootstrap_initial_state()
    yield


app = FastAPI(
    title="Veriflow Fraud Intelligence Platform API",
    description="Enterprise real-time fraud scoring, SHAP explainability, JWT RBAC, and MLOps drift governance.",
    version="2.0.0",
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def enforce_request_limits(request: Request, call_next):
    limited = check_request_limit(request)
    if limited is not None:
        return limited
    return await call_next(request)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = uuid4().hex
    started = perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:
        logger.error("request_failed id=%s error_type=%s", request_id, type(exc).__name__)
        response = JSONResponse(status_code=500, content={"detail": "Internal server error"})
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    logger.info("request id=%s method=%s status=%s duration_ms=%.1f",
                request_id, request.method, response.status_code, (perf_counter() - started) * 1000)
    return response


@app.get("/api/ready", tags=["System"])
def readiness():
    try:
        with get_session_local()() as db:
            db.execute(text("SELECT 1"))
        get_predictor().ensure_loaded()
    except Exception:
        return JSONResponse(status_code=503, content={"status": "unavailable"})
    return {"status": "ready"}


@app.get("/health", response_model=HealthResponse, tags=["System"])
@app.get("/api/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    bundle = get_predictor().ensure_loaded()
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        database_backend=get_active_backend(),
        model_loaded=True,
        active_model=bundle["display_name"],
        active_model_version=bundle["model_version"],
    )


app.include_router(auth.router)
app.include_router(predict.router)
app.include_router(models.router)
app.include_router(monitoring.router)
app.include_router(transactions.router)
app.include_router(datasets.router)
app.include_router(cases.router)
