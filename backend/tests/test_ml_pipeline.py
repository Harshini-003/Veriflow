"""Phase 1 tests: ML data pipeline, MLflow 4-model benchmark, SHAP, and PSI drift."""

from __future__ import annotations

import json
import mlflow
import pandas as pd

from app.core.config import get_settings
from app.ml.data_pipeline import (
    adapt_to_canonical,
    build_preprocessor,
    compute_baseline_stats,
    detect_schema,
    generate_synthetic_transactions,
    split_dataset,
)
from app.ml.drift_detector import calculate_psi, evaluate_drift
from app.ml.predictor import FraudPredictor
from app.ml.retrain import execute_retraining_pipeline
from app.ml.train_compare import train_and_evaluate


def test_leakage_free_split_and_adapters():
    df = generate_synthetic_transactions(n_samples=1000, fraud_rate=0.04, seed=11)
    x_train, x_test, y_train, y_test = split_dataset(df, test_size=0.2, random_state=11)
    assert set(x_train.index).isdisjoint(set(x_test.index))
    assert abs(y_train.mean() - y_test.mean()) < 0.01

    pre = build_preprocessor()
    xt = pre.fit_transform(x_train)
    xv = pre.transform(x_test)
    assert xt.shape[1] == xv.shape[1]

    cc = pd.DataFrame({"Time": [0.0, 42000.0], "V1": [0.2, -3.1], "Amount": [20.0, 900.0], "Class": [0, 1]})
    assert detect_schema(cc) == "kaggle_creditcard"
    assert list(adapt_to_canonical(cc)["is_fraud"]) == [0, 1]


def test_mlflow_training_shap_and_promotion(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "models_dir", tmp_path / "models")
    monkeypatch.setattr(settings, "candidates_dir", tmp_path / "models" / "candidates")
    monkeypatch.setattr(settings, "data_raw_dir", tmp_path / "raw")
    monkeypatch.setattr(settings, "data_processed_dir", tmp_path / "processed")
    monkeypatch.setattr(settings, "mlruns_dir", tmp_path / "mlruns")
    monkeypatch.setattr(settings, "mlflow_tracking_uri", (tmp_path / "mlruns").as_uri())
    monkeypatch.setattr("app.ml.predictor._predictor_singleton", None)
    summary = train_and_evaluate(n_samples=1500, seed=42, trigger_reason="pytest_phase1")
    assert {m["model_key"] for m in summary["models"]} == {
        "logistic_regression",
        "random_forest",
        "xgboost",
        "isolation_forest",
    }

    mlflow.set_tracking_uri(settings.mlflow_uri)
    exp = mlflow.get_experiment_by_name(settings.mlflow_experiment_name)
    assert exp is not None

    predictor = FraudPredictor()
    predictor.reload()
    payload = {
            "transaction_id": "TXN-TEST-1",
            "amount": 4200.0,
            "merchant_category": "crypto_exchange",
            "device_type": "emulator",
            "card_present": 0,
            "country_mismatch": 1,
            "hour_of_day": 2,
            "is_weekend": 1,
            "tx_count_1h": 15,
            "tx_count_24h": 28,
            "distance_from_home_km": 2200.0,
            "account_age_days": 10,
    }
    res = predictor.score_transaction(payload)
    assert res["decision"] in {"APPROVE", "REVIEW", "BLOCK"}
    assert len(res["top_drivers"]) > 0
    assert res["plain_english_explanation"]

    previous_run = predictor.get_model_info()["champion_run_id"]
    challenger = execute_retraining_pipeline(n_samples=1100, seed=42)
    assert challenger["status"] == "COMPLETED"
    assert FraudPredictor().get_model_info()["champion_run_id"] == previous_run
    for key in ("logistic_regression", "random_forest", "xgboost", "isolation_forest"):
        promoted = predictor.promote_model(key)
        restarted = FraudPredictor()
        assert restarted.get_model_info()["champion_run_id"] == promoted["champion_run_id"]
        explained = restarted.score_transaction(payload)
        assert explained["model_key"] == key
        rebuilt = explained["base_value"] + explained["omitted_contribution"] + sum(
            driver["shap_value"] for driver in explained["top_drivers"]
        )
        assert abs(rebuilt - explained["model_output"]) < 1e-4

    rolled_back = FraudPredictor().rollback_model()
    assert rolled_back["champion_key"] == "xgboost"
    assert FraudPredictor().get_model_info()["champion_run_id"] == rolled_back["champion_run_id"]


def test_psi_and_ks_drift(tmp_path):
    assert calculate_psi([0.5, 0.5], [0.5, 0.5]) == 0.0
    assert calculate_psi([0.85, 0.15], [0.15, 0.85]) > 0.25

    ref = generate_synthetic_transactions(n_samples=600, seed=5)
    x_tr, _, _, _ = split_dataset(ref, test_size=0.2, random_state=5)
    b_path = tmp_path / "baseline_stats.json"
    b_path.write_text(json.dumps(compute_baseline_stats(x_tr)), encoding="utf-8")

    severe = evaluate_drift(baseline_path=b_path, simulate_shift="severe", sample_size=500)
    assert severe["drift_detected"] is True
    assert severe["status_level"] == "CRITICAL"
