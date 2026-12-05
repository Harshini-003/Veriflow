"""Regression coverage for public authentication and privileged actions."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes import auth, datasets, models, monitoring, transactions
from app.api.schemas import TransactionRequest
from app.core.config import get_settings
from app.core.security import generate_api_key, hash_password
from app.db.connection import get_session_local, reset_engine_for_testing
from app.db.models import DatasetBatch
from app.db.repository import create_user, log_transaction_prediction


PASSWORD = "Test account only 42!"


def test_auth_signup_login_demo_and_rbac(tmp_path, monkeypatch):
    reset_engine_for_testing(f"sqlite:///{(tmp_path / 'auth.db').as_posix()}")
    test_app = FastAPI()
    for module in (auth, datasets, models, monitoring, transactions):
        test_app.include_router(module.router)
    client = TestClient(test_app)
    signup = {"full_name": "Example Analyst", "email": "analyst@example.com", "password": PASSWORD}
    demo_settings = get_settings()
    monkeypatch.setattr(demo_settings, "demo_enabled", False)

    assert client.get("/api/transactions").status_code == 401
    assert client.post("/api/auth/signup", json={**signup, "role": "Admin"}).status_code == 422
    assert client.post("/api/auth/demo-login").status_code == 404

    registered = client.post("/api/auth/signup", json=signup)
    assert registered.status_code == 201
    assert registered.json()["user"]["role"] == "Risk Analyst"
    assert "api_key" not in registered.json()["user"]
    logged_in = client.post("/api/auth/login", json=signup)
    assert logged_in.status_code == 200
    headers = {"Authorization": f"Bearer {logged_in.json()['access_token']}"}
    assert client.post("/api/models/promote", json={"model_key": "random_forest"}, headers=headers).status_code == 403
    assert client.post("/api/models/rollback", headers=headers).status_code == 403
    assert client.post("/api/monitoring/retrain", headers=headers).status_code == 403
    assert client.put("/api/settings", json={"medium_threshold": 40, "high_threshold": 70}, headers=headers).status_code == 403

    with get_session_local()() as db:
        admin = create_user(db, "Test Administrator", "admin@example.com", hash_password(PASSWORD), "Admin", generate_api_key())
        assert admin.role == "Admin"
    admin_login = client.post("/api/auth/login", json={"email": "admin@example.com", "password": PASSWORD})
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    assert client.put("/api/settings", json={"medium_threshold": 40, "high_threshold": 70}, headers=admin_headers).status_code == 200

    with get_session_local()() as db:
        owner_id = registered.json()["user"]["id"]
        db.add(DatasetBatch(
            batch_id="BATCH-OWNED", filename="owner.csv", execution_mode="standard_batch",
            row_count=0, flagged_count=0, avg_risk_score=0, max_risk_score=0, max_risk_amount=0,
            model_used="test", schema_profile_json={}, global_shap_json=[], histogram_json=[],
            scored_csv_path="unused.csv", analyst_id=owner_id,
        ))
        log_transaction_prediction(
            db, TransactionRequest(transaction_id="=test-cell", amount=100.0).model_dump(),
            {"transaction_id": "=test-cell", "fraud_probability": 0.1, "risk_score": 10, "decision": "APPROVE", "risk_tier": "LOW",
             "model_key": "test", "model_version": "test", "top_drivers": [], "plain_english_explanation": "test"},
            analyst_id=owner_id,
        )
    assert client.get("/api/datasets/BATCH-OWNED", headers=headers).status_code == 200
    assert client.get("/api/datasets/history", headers=admin_headers).json() == []
    assert client.get("/api/datasets/BATCH-OWNED", headers=admin_headers).status_code == 404
    assert client.get("/api/datasets/BATCH-OWNED/export", headers=admin_headers).status_code == 404
    owner_export = client.get("/api/transactions/export.csv", headers=headers)
    assert "'=test-cell" in owner_export.text
    assert "=test-cell" not in client.get("/api/transactions/export.csv", headers=admin_headers).text

    monkeypatch.setattr(demo_settings, "app_env", "demo")
    monkeypatch.setattr(demo_settings, "demo_enabled", True)
    assert client.post("/api/auth/login", json={"email": "admin@example.com", "password": PASSWORD}).status_code == 401
    assert client.get("/api/auth/me", headers=admin_headers).status_code == 401
    assert client.post("/api/auth/demo-login", json={"role": "Admin"}).status_code == 403
    a = client.post("/api/auth/demo-login").json()["user"]
    b = client.post("/api/auth/demo-login").json()["user"]
    assert a["role"] == b["role"] == "Risk Analyst"
    assert a["id"] != b["id"]
