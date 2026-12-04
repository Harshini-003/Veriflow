"""Exercise investigation transitions and access control with isolated SQLite."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes.cases import router
from app.core.security import get_current_user
from app.db.connection import get_session_local, reset_engine_for_testing
from app.db.models import TransactionAudit, User


def test_investigation_outcome_history_and_ownership(tmp_path):
    reset_engine_for_testing(f"sqlite:///{(tmp_path / 'cases.db').as_posix()}")
    with get_session_local()() as db:
        owner = User(full_name="Owner", email="owner@example.com", hashed_password="unused",
                     api_key="unused", role="Risk Analyst")
        other = User(full_name="Other", email="other@example.com", hashed_password="unused",
                     api_key="unused", role="Risk Analyst")
        db.add_all([owner, other])
        db.flush()
        txn = TransactionAudit(
            transaction_id="CASE-TEST", amount=123, merchant_category="retail", device_type="mobile_ios",
            card_present=True, country_mismatch=False, hour_of_day=1, tx_count_1h=1, tx_count_24h=2,
            distance_from_home_km=3, account_age_days=4, payload_json={}, fraud_probability=.8,
            risk_score=80, decision="BLOCK", risk_tier="HIGH", model_key="test", model_version="test",
            shap_drivers_json=[], plain_english_explanation="Synthetic record", analyst_id=owner.id,
        )
        db.add(txn)
        db.flush()
        txn_id = txn.id
        db.commit()
        for user in (owner, other):
            db.refresh(user)
            db.expunge(user)

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: owner
    with TestClient(app) as client:
        assert client.get("/api/cases/queue").json()[0]["transaction_row_id"] == txn_id
        response = client.post("/api/cases", json={"transaction_row_id": txn_id})
        assert response.status_code == 201
        case_url = f"/api/cases/{response.json()['id']}"
        assert client.post("/api/cases", json={"transaction_row_id": txn_id}).status_code == 409
        assert client.patch(case_url, json={"status": "RESOLVED"}).status_code == 422
        assert client.patch(case_url, json={
            "status": "RESOLVED", "outcome": "LEGITIMATE", "note": "Reviewed synthetic signal."
        }).status_code == 200
        assert client.get(case_url + "/history").json()[0]["details"]["outcome"] == "LEGITIMATE"
        assert client.get("/api/audit").status_code == 403
        app.dependency_overrides[get_current_user] = lambda: other
        assert client.get("/api/cases").json() == []
        assert client.get(case_url + "/history").status_code == 404
        assert client.patch(case_url, json={"status": "OPEN"}).status_code == 404
