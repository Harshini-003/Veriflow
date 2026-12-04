"""Tests for Universal CSV Upload, Auto-Schema Profiler, Dynamic Auto-Train, and Unlabeled Anomaly Engine."""

from __future__ import annotations

import pandas as pd
from fastapi.testclient import TestClient

from app.db.connection import reset_engine_for_testing
from app.main import app


def test_csv_templates_profile_standard_supervised_and_unlabeled_flows(tmp_path):
    db_file = tmp_path / "datasets_test.db"
    reset_engine_for_testing(f"sqlite:///{db_file.as_posix()}")

    with TestClient(app) as client:
        signup = client.post("/api/auth/signup", json={"full_name": "Example Analyst", "email": "csv@example.com", "password": "Test account only 42!"})
        assert signup.status_code == 201
        token = signup.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Sample Templates & Standard Batch Scoring
        tpl_cc = client.get("/api/datasets/templates/credit_card")
        assert tpl_cc.status_code == 200
        assert "merchant_category" in tpl_cc.text

        prof_cc = client.post(
            "/api/datasets/profile",
            headers=headers,
            files={"file": ("sample_cc.csv", tpl_cc.content, "text/csv")},
        )
        assert prof_cc.status_code == 200
        assert prof_cc.json()["recommended_mode"] == "standard_batch"
        assert len(prof_cc.json()["preview_rows"]) == 10

        std_res = client.post(
            "/api/datasets/upload-analyze",
            headers=headers,
            files={"file": ("sample_cc.csv", tpl_cc.content, "text/csv")},
            data={"mode": "auto"},
        )
        assert std_res.status_code == 200
        std_json = std_res.json()
        assert std_json["execution_mode"] == "standard_batch"
        assert std_json["row_count"] == 40
        assert len(std_json["histogram"]) == 10
        assert len(std_json["global_drivers"]) > 0
        assert std_json["rows"][0]["plain_english_explanation"]

        # Export CSV
        exp_res = client.get(f"/api/datasets/{std_json['batch_id']}/export", headers=headers)
        assert exp_res.status_code == 200
        assert "veriflow_risk_score" in exp_res.text

        # 2. Unlabeled Retail Billing CSV -> Isolation Forest Anomaly Engine
        tpl_retail = client.get("/api/datasets/templates/retail_billing")
        assert tpl_retail.status_code == 200
        retail_res = client.post(
            "/api/datasets/upload-analyze",
            headers=headers,
            files={"file": ("retail_billing.csv", tpl_retail.content, "text/csv")},
            data={"mode": "auto"},
        )
        assert retail_res.status_code == 200
        retail_json = retail_res.json()
        assert retail_json["execution_mode"] == "unlabeled_anomaly"
        assert retail_json["flagged_count"] >= 1
        assert retail_json["rows"][0]["decision"] in {"SUSPICIOUS", "NORMAL"}
        assert len(retail_json["rows"][0]["top_drivers"]) > 0

        # 3. Custom Labeled Domain CSV -> Custom Supervised Auto-Train + MLflow + SHAP
        custom_df = pd.DataFrame(
            {
                "claim_id": [f"CLM-{i}" for i in range(40)],
                "region": ["East", "West", "North", "South"] * 10,
                "claim_amount": [120 + i * 25 if i < 30 else 4200 + i * 100 for i in range(40)],
                "prior_claims": [0 if i < 30 else 4 for i in range(40)],
                "policy_age_days": [800 - i * 10 if i < 30 else 15 for i in range(40)],
                "fraud": [0] * 30 + [1] * 10,
            }
        )
        custom_csv = custom_df.to_csv(index=False).encode("utf-8")
        cust_res = client.post(
            "/api/datasets/upload-analyze",
            headers=headers,
            files={"file": ("custom_claims.csv", custom_csv, "text/csv")},
            data={"mode": "auto"},
        )
        assert cust_res.status_code == 200
        cust_json = cust_res.json()
        assert cust_json["execution_mode"] == "custom_supervised"
        assert cust_json["target_column"] == "fraud"
        assert cust_json["metrics"] is not None
        assert cust_json["metrics"]["roc_auc"] > 0.7

        # History & Batch detail query
        hist = client.get("/api/datasets/history", headers=headers)
        assert hist.status_code == 200
        assert len(hist.json()) >= 3

        detail = client.get(f"/api/datasets/{cust_json['batch_id']}?risk_tier=HIGH", headers=headers)
        assert detail.status_code == 200
        assert detail.json()["batch_id"] == cust_json["batch_id"]
