"""Phase 2 tests: Prediction, SHAP, Models, Drift, Retrain, Ledger CSV, and Settings."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.security import generate_api_key, hash_password
from app.db.connection import get_session_local, reset_engine_for_testing
from app.db.repository import create_user
from app.main import app


def test_full_authenticated_api_flows(tmp_path):
    db_file = tmp_path / "endpoints_test.db"
    reset_engine_for_testing(f"sqlite:///{db_file.as_posix()}")

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["database_backend"] == "sqlite"

        # Landing preview works without auth and doesn't crash
        preview = client.post(
            "/api/predict/preview",
            json={
                "transaction_id": "TXN-PREVIEW",
                "amount": 2900.0,
                "merchant_category": "electronics",
                "device_type": "web_desktop",
                "card_present": 0,
                "country_mismatch": 1,
                "hour_of_day": 2,
                "is_weekend": 1,
                "tx_count_1h": 6,
                "tx_count_24h": 11,
                "distance_from_home_km": 1800.0,
                "account_age_days": 45,
            },
        )
        assert preview.status_code == 200
        assert preview.json()["plain_english_explanation"]

        # Auth as Risk Analyst
        signup = client.post("/api/auth/signup", json={"full_name": "Example Analyst", "email": "api@example.com", "password": "Test account only 42!"})
        assert signup.status_code == 201
        token = signup.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # /api/predict
        pred = client.post(
            "/api/predict",
            headers=headers,
            json={
                "transaction_id": "TXN-E2E-888",
                "amount": 4900.0,
                "merchant_category": "crypto_exchange",
                "device_type": "emulator",
                "card_present": 0,
                "country_mismatch": 1,
                "hour_of_day": 1,
                "is_weekend": 1,
                "tx_count_1h": 16,
                "tx_count_24h": 28,
                "distance_from_home_km": 3100.0,
                "account_age_days": 10,
            },
        )
        assert pred.status_code == 200
        p_json = pred.json()
        assert p_json["transaction_id"] == "TXN-E2E-888"
        assert p_json["decision"] in {"APPROVE", "REVIEW", "BLOCK"}
        assert len(p_json["top_drivers"]) > 0

        # /api/transactions + CSV export
        ledger = client.get("/api/transactions?search=TXN-E2E-888", headers=headers)
        assert ledger.status_code == 200
        assert ledger.json()["total"] == 1
        assert ledger.json()["kpis"]["total_scanned"] >= 1
        assert ledger.json()["kpis"]["average_scoring_ms"] >= 0

        csv_res = client.get("/api/transactions/export.csv", headers=headers)
        assert csv_res.status_code == 200
        assert "TXN-E2E-888" in csv_res.text

        # /api/models
        models_res = client.get("/api/models", headers=headers)
        assert models_res.status_code == 200
        assert len(models_res.json()["arena_models"]) == 4

        # /api/monitoring/drift
        drift_res = client.get("/api/monitoring/drift?simulate_shift=severe", headers=headers)
        assert drift_res.status_code == 200
        assert drift_res.json()["drift_detected"] is True

        # Privileged mutations use an explicitly created administrator.
        with get_session_local()() as db:
            create_user(db, "Test Admin", "api-admin@example.com", hash_password("Test account only 42!"), "Admin", generate_api_key())
        admin_login = client.post("/api/auth/login", json={"email": "api-admin@example.com", "password": "Test account only 42!"})
        assert admin_login.status_code == 200
        headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

        previous = models_res.json()["champion_key"]
        challenger = "random_forest" if previous != "random_forest" else "logistic_regression"
        promoted = client.post("/api/models/promote", headers=headers, json={"model_key": challenger})
        assert promoted.status_code == 200
        assert promoted.json()["version_history"][0]["model_key"] == challenger
        restored = client.post("/api/models/rollback", headers=headers)
        assert restored.status_code == 200
        assert restored.json()["version_history"][0]["model_key"] == previous

        # /api/settings GET & PUT
        settings_res = client.put(
            "/api/settings",
            headers=headers,
            json={
                "medium_threshold": 35.0,
                "high_threshold": 75.0,
                "psi_moderate_threshold": 0.12,
                "psi_critical_threshold": 0.28,
            },
        )
        assert settings_res.status_code == 200
        assert settings_res.json()["high_threshold"] == 75.0

        # /api/monitoring/retrain
        retrain_res = client.post(
            "/api/monitoring/retrain",
            headers=headers,
            json={"trigger_reason": "pytest_phase2", "n_samples": 1200, "seed": 99},
        )
        assert retrain_res.status_code == 200
        assert retrain_res.json()["status"] == "COMPLETED"
