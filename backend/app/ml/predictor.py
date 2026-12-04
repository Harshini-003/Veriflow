"""Real-time fraud predictor, dynamic threshold classifier, and Admin model promotion."""

from __future__ import annotations

import json
from pathlib import Path
from threading import RLock
from typing import Any
from uuid import UUID, uuid4
import joblib
import numpy as np
import pandas as pd

from app.core.config import get_settings
from app.ml.artifacts import write_bundle
from app.ml.data_pipeline import engineer_features
from app.ml.shap_explainer import compute_global_shap_summary, explain_transaction
from app.ml.train_compare import score_isolation_forest, train_and_evaluate


_activation_lock = RLock()


def _artifact_id(value: str) -> str:
    """Validate an identifier before resolving a trusted server artifact."""
    if UUID(value).hex != value:
        raise ValueError("Invalid model artifact identifier.")
    return value


class FraudPredictor:
    """Loads active champion bundle, scores live transactions, and supports Admin promotion."""

    def __init__(self, bundle_path: Path | None = None) -> None:
        settings = get_settings()
        self.settings = settings
        self.bundle_path = bundle_path or (settings.models_dir / "champion_bundle.joblib")
        self.bundle: dict[str, Any] | None = None
        self._loaded_revision: tuple[int, int] | None = None

    def ensure_loaded(self) -> dict[str, Any]:
        with _activation_lock:
            if not self.bundle_path.exists():
                train_and_evaluate(trigger_reason="auto_bootstrap")
            stat = self.bundle_path.stat()
            revision = (stat.st_mtime_ns, stat.st_size)
            if self.bundle is None or revision != self._loaded_revision:
                self.bundle = joblib.load(self.bundle_path)
                self._loaded_revision = revision
            return self.bundle

    def reload(self) -> dict[str, Any]:
        with _activation_lock:
            self._loaded_revision = None
            return self.ensure_loaded()

    def get_baseline_path(self) -> Path:
        bundle = self.ensure_loaded()
        release_id = bundle.get("release_id")
        if release_id:
            return self.settings.models_dir / "releases" / _artifact_id(release_id) / "reference" / "baseline_stats.json"
        return self.settings.data_processed_dir / "baseline_stats.json"

    def classify(
        self,
        risk_score: float,
        medium_threshold: float | None = None,
        high_threshold: float | None = None,
    ) -> tuple[str, str]:
        """Return (decision, risk_tier) for a 0-100 risk score."""
        med = medium_threshold if medium_threshold is not None else self.settings.risk_medium_threshold
        high = high_threshold if high_threshold is not None else self.settings.risk_high_threshold
        if risk_score >= high:
            return "BLOCK", "HIGH"
        if risk_score >= med:
            return "REVIEW", "MEDIUM"
        return "APPROVE", "LOW"

    def score_transaction(
        self,
        payload: dict[str, Any],
        medium_threshold: float | None = None,
        high_threshold: float | None = None,
    ) -> dict[str, Any]:
        """Predict fraud probability, risk score, decision, and SHAP explanation."""
        bundle = self.ensure_loaded()
        raw_df = pd.DataFrame([payload])
        eng_df = engineer_features(raw_df)
        x_transformed = bundle["preprocessor"].transform(eng_df)

        estimator = bundle["estimator"]
        model_key = bundle["model_key"]

        if model_key == "isolation_forest":
            bounds = bundle["isolation_bounds"]
            prob = float(score_isolation_forest(estimator, x_transformed, bounds["ref_min"], bounds["ref_max"])[0])
        else:
            prob = float(estimator.predict_proba(x_transformed)[0, 1])

        prob = float(np.clip(prob, 0.0, 1.0))
        risk_score = round(prob * 100.0, 2)
        decision, risk_tier = self.classify(risk_score, medium_threshold, high_threshold)

        explanation = explain_transaction(
            estimator=estimator,
            x_transformed=x_transformed[0],
            feature_names=bundle["feature_names"],
            raw_engineered_row=eng_df.iloc[0],
            background_transformed=bundle["background_sample"],
            model_name=model_key,
            risk_score=risk_score,
            decision=decision,
        )

        return {
            "transaction_id": payload.get("transaction_id", "TXN-LIVE"),
            "fraud_probability": round(prob, 4),
            "anomaly_score": round(prob, 4) if model_key == "isolation_forest" else None,
            "score_kind": "normalized_anomaly" if model_key == "isolation_forest" else "uncalibrated_probability",
            "score_kind": "normalized_anomaly" if model_key == "isolation_forest" else "uncalibrated_probability",
            "risk_score": risk_score,
            "decision": decision,
            "risk_tier": risk_tier,
            "is_blocked": decision == "BLOCK",
            "model_name": bundle["display_name"],
            "model_key": model_key,
            "model_version": bundle["model_version"],
            "base_value": explanation["base_value"],
            "model_output": explanation["model_output"],
            "explanation_space": explanation["explanation_space"],
            "omitted_contribution": explanation["omitted_contribution"],
            "top_drivers": explanation["top_drivers"],
            "plain_english_explanation": explanation["plain_english_explanation"],
        }

    def promote_model(self, model_key: str) -> dict[str, Any]:
        """Activate a candidate together with the preprocessing from its training run."""
        with _activation_lock:
            bundle = self.ensure_loaded()
            replacement = self._candidate_bundle(model_key, bundle)
            if replacement["run_id"] != bundle["run_id"]:
                self._activate(replacement, bundle)
            return self.get_model_info()

    def _candidate_bundle(self, model_key: str, current_bundle: dict[str, Any]) -> dict[str, Any]:
        summary_path = self.settings.models_dir / "arena_summary.json"
        if not summary_path.exists():
            raise ValueError(f"Candidate model '{model_key}' artifact not found.")

        arena = json.loads(summary_path.read_text(encoding="utf-8"))
        match = next((m for m in arena.get("models", []) if m["model_key"] == model_key), None)
        if match is None:
            raise ValueError(f"Model '{model_key}' not present in current arena summary.")

        release_id = arena.get("release_id")
        if release_id:
            directory = self.settings.models_dir / "releases" / _artifact_id(release_id)
            bundle = joblib.load(directory / "training_bundle.joblib")
            new_estimator = joblib.load(directory / f"{match['model_key']}.joblib")["estimator"]
        else:
            bundle = current_bundle
            candidate_path = self.settings.candidates_dir / f"{match['model_key']}.joblib"
            if not candidate_path.exists():
                raise ValueError(f"Candidate model '{model_key}' artifact not found.")
            new_estimator = joblib.load(candidate_path)

        global_shap = compute_global_shap_summary(
            new_estimator,
            x_transformed_sample=bundle["background_sample"],
            feature_names=bundle["feature_names"],
            model_name=model_key,
        )

        return {
            **bundle,
            "model_key": model_key,
            "display_name": match["display_name"],
            "model_version": match["model_version"],
            "run_id": match["run_id"],
            "estimator": new_estimator,
            "metrics": {
                k: match[k]
                for k in ("roc_auc", "pr_auc", "f1", "precision", "recall", "cv_roc_auc", "cv_pr_auc")
            },
            "global_shap": global_shap,
        }

    def _activate(self, new_bundle: dict[str, Any], current_bundle: dict[str, Any]) -> None:
        snapshot_id = uuid4().hex
        snapshot_path = self.bundle_path.parent / "history" / f"{snapshot_id}.joblib"
        write_bundle(snapshot_path, current_bundle)
        write_bundle(self.bundle_path, {**new_bundle, "previous_snapshot": snapshot_id})
        self.reload()

    def rollback_model(self) -> dict[str, Any]:
        """Restore the previously active model and its preprocessing after any restart."""
        with _activation_lock:
            current_bundle = self.ensure_loaded()
            snapshot = current_bundle.get("previous_snapshot")
            if not snapshot:
                raise ValueError("No previous active model is available.")
            path = self.bundle_path.parent / "history" / f"{_artifact_id(snapshot)}.joblib"
            if not path.exists():
                raise ValueError("The previous active model artifact is missing.")
            self._activate(joblib.load(path), current_bundle)
            return self.get_model_info()

    def get_model_info(self) -> dict[str, Any]:
        bundle = self.ensure_loaded()
        summary_path = self.settings.models_dir / "arena_summary.json"
        arena = (
            json.loads(summary_path.read_text(encoding="utf-8"))
            if summary_path.exists()
            else {"models": [], "global_shap": bundle.get("global_shap", [])}
        )
        return {
            "champion_key": bundle["model_key"],
            "champion_name": bundle["display_name"],
            "champion_version": bundle["model_version"],
            "champion_run_id": bundle["run_id"],
            "trained_at": bundle["trained_at"],
            "metrics": bundle["metrics"],
            "global_shap": bundle.get("global_shap", []),
            "rollback_available": bool(bundle.get("previous_snapshot")),
            "recommended_model_key": arena.get("champion_key"),
            "dataset_id": arena.get("dataset_id"),
            "dataset_source": arena.get("dataset_source"),
            "selection_metric": arena.get("selection_metric"),
            "arena_models": arena.get("models", []),
            "can_rollback": bool(bundle.get("previous_snapshot")),
        }


_predictor_singleton: FraudPredictor | None = None


def get_predictor() -> FraudPredictor:
    global _predictor_singleton
    if _predictor_singleton is None:
        _predictor_singleton = FraudPredictor()
    return _predictor_singleton
