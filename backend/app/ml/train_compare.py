"""Imbalance-aware 4-model Stratified CV training, MLflow tracking, and candidate artifact export."""

from __future__ import annotations

import json
from hashlib import sha256
import time
from pathlib import Path
from typing import Any
from uuid import uuid4
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from app.core.config import get_settings
from app.ml.artifacts import write_bundle, write_summary
from app.ml.data_pipeline import (
    build_preprocessor,
    generate_synthetic_transactions,
    load_or_generate_dataset,
    save_processed_artifacts,
    split_dataset,
)
from app.ml.shap_explainer import compute_global_shap_summary


def _downsample_curve(x: np.ndarray, y: np.ndarray, max_points: int = 80) -> tuple[list[float], list[float]]:
    if len(x) <= max_points:
        return [round(float(v), 4) for v in x], [round(float(v), 4) for v in y]
    idx = np.linspace(0, len(x) - 1, max_points, dtype=int)
    return [round(float(x[i]), 4) for i in idx], [round(float(y[i]), 4) for i in idx]


def score_isolation_forest(
    model: IsolationForest,
    x_transformed: np.ndarray,
    ref_min: float,
    ref_max: float,
) -> np.ndarray:
    """Map Isolation Forest scores onto a bounded, uncalibrated anomaly scale."""
    anomaly_raw = -model.decision_function(x_transformed)
    span = max(ref_max - ref_min, 1e-6)
    return np.clip((anomaly_raw - ref_min) / span, 0.0, 1.0)


def _compute_metrics(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> dict[str, Any]:
    y_pred = (y_prob >= threshold).astype(int)
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    pr_prec, pr_rec, _ = precision_recall_curve(y_true, y_prob)
    roc_x, roc_y = _downsample_curve(fpr, tpr)
    pr_x, pr_y = _downsample_curve(pr_rec, pr_prec)
    tn, fp, fn, tp = (int(value) for value in confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel())

    return {
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "threshold": threshold,
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "false_positive_rate": round(fp / max(tn + fp, 1), 4),
        "false_negative_rate": round(fn / max(fn + tp, 1), 4),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "roc_curve": {"fpr": roc_x, "tpr": roc_y},
        "pr_curve": {"recall": pr_x, "precision": pr_y},
    }


def _next_model_version(models_dir: Path) -> str:
    summary_path = models_dir / "arena_summary.json"
    if not summary_path.exists():
        return "v1.0.0"
    try:
        prev = json.loads(summary_path.read_text(encoding="utf-8"))
        prev_ver = str(prev.get("champion_version", "v1.0.0")).lstrip("v")
        major, minor, patch = [int(p) for p in prev_ver.split(".")]
        return f"v{major}.{minor + 1}.{patch}"
    except Exception:
        return "v1.0.0"


def train_and_evaluate(
    csv_path: Path | None = None,
    n_samples: int = 15000,
    seed: int = 42,
    trigger_reason: str = "initial_training",
    activate_if_missing: bool = True,
) -> dict[str, Any]:
    """Train 4 fraud models with leakage-free CV+SMOTE, log to MLflow, and save champion & candidates."""
    settings = get_settings()
    settings.ensure_directories()

    df = (
        load_or_generate_dataset(csv_path=csv_path, seed=seed, save_raw=False)
        if csv_path is not None
        else generate_synthetic_transactions(n_samples=n_samples, seed=seed, fraud_rate=0.022)
    )
    df = df.drop_duplicates(subset=[column for column in df.columns if column != "transaction_id"])
    x_train, x_test, y_train, y_test = split_dataset(df, test_size=0.2, random_state=seed)

    y_train_arr = y_train.to_numpy(dtype=int)
    y_test_arr = y_test.to_numpy(dtype=int)
    if min(np.bincount(y_train_arr, minlength=2)) < 6 or len(np.unique(y_test_arr)) != 2:
        raise ValueError("Training requires at least six examples of each class in training and both classes in test.")
    fraud_rate = float(np.clip(y_train_arr.mean(), 0.005, 0.25))

    mlflow.set_tracking_uri(settings.mlflow_uri)
    mlflow.set_experiment(settings.mlflow_experiment_name)

    model_version = _next_model_version(settings.models_dir)
    release_id = uuid4().hex
    release_dir = settings.models_dir / "releases" / release_id
    release_dir.mkdir(parents=True)
    save_processed_artifacts(x_train, x_test, y_train, y_test, output_dir=release_dir / "reference")
    dataset_id = sha256(pd.util.hash_pandas_object(df, index=False).values.tobytes()).hexdigest()
    dataset_source = "external_csv" if csv_path is not None else "veriflow_synthetic_generator"
    skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=seed)
    folds = []
    for train_idx, val_idx in skf.split(x_train, y_train_arr):
        fold_preprocessor = build_preprocessor()
        train_fold = fold_preprocessor.fit_transform(x_train.iloc[train_idx])
        val_fold = fold_preprocessor.transform(x_train.iloc[val_idx])
        folds.append((train_fold, val_fold, y_train_arr[train_idx], y_train_arr[val_idx]))

    preprocessor = build_preprocessor()
    x_train_t = preprocessor.fit_transform(x_train)
    x_test_t = preprocessor.transform(x_test)
    feature_names = [str(f) for f in preprocessor.get_feature_names_out()]

    min_fold_count = min(int(np.bincount(y, minlength=2).min()) for _, _, y, _ in folds)

    def target_counts(labels: np.ndarray) -> dict[int, int]:
        counts = np.bincount(labels, minlength=2)
        minority = int(np.argmin(counts))
        return {minority: max(int(counts[minority]), int(0.35 * counts.max()))}

    def make_smote() -> SMOTE:
        return SMOTE(random_state=seed, sampling_strategy=target_counts, k_neighbors=min(5, min_fold_count - 1))

    candidates: dict[str, dict[str, Any]] = {
        "logistic_regression": {
            "display_name": "Logistic Regression",
            "factory": lambda: ImbPipeline(
                steps=[
                    ("smote", make_smote()),
                    ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=seed)),
                ]
            ),
            "supervised": True,
        },
        "random_forest": {
            "display_name": "Random Forest",
            "factory": lambda: ImbPipeline(
                steps=[
                    ("smote", make_smote()),
                    (
                        "clf",
                        RandomForestClassifier(
                            n_estimators=140,
                            max_depth=12,
                            min_samples_leaf=2,
                            class_weight="balanced_subsample",
                            n_jobs=2,
                            random_state=seed,
                        ),
                    ),
                ]
            ),
            "supervised": True,
        },
        "xgboost": {
            "display_name": "XGBoost",
            "factory": lambda: ImbPipeline(
                steps=[
                    ("smote", make_smote()),
                    (
                        "clf",
                        XGBClassifier(
                            n_estimators=160,
                            max_depth=5,
                            learning_rate=0.08,
                            subsample=0.85,
                            colsample_bytree=0.85,
                            eval_metric="logloss",
                            random_state=seed,
                            n_jobs=2,
                        ),
                    ),
                ]
            ),
            "supervised": True,
        },
        "isolation_forest": {
            "display_name": "Isolation Forest",
            "factory": lambda: IsolationForest(
                n_estimators=140,
                contamination="auto",
                random_state=seed,
                n_jobs=2,
            ),
            "supervised": False,
        },
    }

    arena_results: list[dict[str, Any]] = []
    fitted_estimators: dict[str, Any] = {}
    isolation_bounds: dict[str, float] = {"ref_min": -0.2, "ref_max": 0.2}

    for model_key, spec in candidates.items():
        t0 = time.perf_counter()
        with mlflow.start_run(run_name=f"{model_key}_{model_version}") as run:
            mlflow.set_tag("model_key", model_key)
            mlflow.set_tag("display_name", spec["display_name"])
            mlflow.set_tag("model_version", model_version)
            mlflow.set_tag("trigger_reason", trigger_reason)

            cv_pr_scores: list[float] = []
            cv_roc_scores: list[float] = []

            for train_fold, val_fold, train_labels, val_labels in folds:
                fold_model = spec["factory"]()
                if spec["supervised"]:
                    fold_model.fit(train_fold, train_labels)
                    val_prob = fold_model.predict_proba(val_fold)[:, 1]
                else:
                    fold_model.fit(train_fold)
                    ref_min, ref_max = np.percentile(-fold_model.decision_function(train_fold), [1, 99])
                    val_prob = score_isolation_forest(fold_model, val_fold, float(ref_min), float(ref_max))
                cv_roc_scores.append(float(roc_auc_score(val_labels, val_prob)))
                cv_pr_scores.append(float(average_precision_score(val_labels, val_prob)))

            if spec["supervised"]:
                full_pipe = spec["factory"]()
                full_pipe.fit(x_train_t, y_train_arr)
                estimator = full_pipe.named_steps["clf"]
                y_test_prob = estimator.predict_proba(x_test_t)[:, 1]
            else:
                estimator = spec["factory"]()
                estimator.fit(x_train_t)
                train_raw = -estimator.decision_function(x_train_t)
                ref_min = float(np.percentile(train_raw, 1))
                ref_max = float(np.percentile(train_raw, 99))
                isolation_bounds = {"ref_min": ref_min, "ref_max": ref_max}
                y_test_prob = score_isolation_forest(estimator, x_test_t, ref_min, ref_max)

            elapsed = round(time.perf_counter() - t0, 3)
            metrics = _compute_metrics(y_test_arr, y_test_prob)
            if spec["supervised"]:
                metrics["brier_score"] = round(float(brier_score_loss(y_test_arr, y_test_prob)), 6)
            cv_roc_mean = round(float(np.mean(cv_roc_scores)), 4)
            cv_pr_mean = round(float(np.mean(cv_pr_scores)), 4)

            mlflow.log_params(
                {
                    "model_key": model_key,
                    "n_train": int(len(x_train_t)),
                    "n_test": int(len(x_test_t)),
                    "fraud_rate": round(fraud_rate, 4),
                    "model_version": model_version,
                    "dataset_id": dataset_id,
                    "dataset_source": dataset_source,
                    "split": "stratified 80% CV/training / 20% held-out test",
                    "seed": seed,
                }
            )
            mlflow.log_metrics(
                {
                    "roc_auc": metrics["roc_auc"],
                    "pr_auc": metrics["pr_auc"],
                    "f1": metrics["f1"],
                    "precision": metrics["precision"],
                    "recall": metrics["recall"],
                    "cv_roc_auc": cv_roc_mean,
                    "cv_pr_auc": cv_pr_mean,
                    "train_seconds": elapsed,
                }
            )
            mlflow.log_dict(
                metrics,
                "evaluation.json",
            )

            fitted_estimators[model_key] = estimator
            write_bundle(release_dir / f"{model_key}.joblib", {"estimator": estimator})

            arena_results.append(
                {
                    "run_id": run.info.run_id,
                    "model_key": model_key,
                    "display_name": spec["display_name"],
                    "model_version": model_version,
                    **metrics,
                    "cv_roc_auc": cv_roc_mean,
                    "cv_pr_auc": cv_pr_mean,
                    "train_seconds": elapsed,
                }
            )

    arena_results.sort(key=lambda r: r["cv_pr_auc"], reverse=True)
    champion = arena_results[0]
    champion_key = champion["model_key"]
    champion_estimator = fitted_estimators[champion_key]

    with mlflow.start_run(run_id=champion["run_id"]):
        mlflow.set_tag("validation_recommendation", "true")
        mlflow.log_dict({"features": feature_names, "isolation_bounds": isolation_bounds}, "feature_schema.json")
        mlflow.sklearn.log_model(
            sk_model=Pipeline([("preprocessor", preprocessor), ("estimator", champion_estimator)]),
            name="model",
            registered_model_name=settings.mlflow_registered_model_name,
            pip_requirements=["scikit-learn", "xgboost", "numpy", "pandas"],
            skops_trusted_types=[
                "numpy.dtype",
                "xgboost.core.Booster",
                "xgboost.sklearn.XGBClassifier",
                "sklearn.tree._tree.Tree",
            ],
        )

    shap_global = compute_global_shap_summary(
        estimator=champion_estimator,
        x_transformed_sample=x_train_t,
        feature_names=feature_names,
        model_name=champion_key,
    )

    trained_at = pd.Timestamp.now("UTC").isoformat()
    bundle = {
        "model_key": champion_key,
        "display_name": champion["display_name"],
        "model_version": model_version,
        "release_id": release_id,
        "run_id": champion["run_id"],
        "preprocessor": preprocessor,
        "estimator": champion_estimator,
        "feature_names": feature_names,
        "background_sample": x_train_t[:120],
        "isolation_bounds": isolation_bounds,
        "metrics": {
            k: champion[k]
            for k in ("roc_auc", "pr_auc", "f1", "precision", "recall", "cv_roc_auc", "cv_pr_auc")
        },
        "global_shap": shap_global,
        "trained_at": trained_at,
    }
    write_bundle(release_dir / "training_bundle.joblib", bundle)

    arena_summary = {
        "champion_key": champion_key,
        "champion_name": champion["display_name"],
        "champion_version": model_version,
        "champion_run_id": champion["run_id"],
        "trained_at": trained_at,
        "trigger_reason": trigger_reason,
        "release_id": release_id,
        "dataset_id": dataset_id,
        "dataset_source": dataset_source,
        "selection_metric": "cv_pr_auc",
        "global_shap": shap_global,
        "models": arena_results,
    }
    write_summary(release_dir / "arena_summary.json", arena_summary)
    write_summary(settings.models_dir / "arena_summary.json", arena_summary)
    active_path = settings.models_dir / "champion_bundle.joblib"
    if activate_if_missing and not active_path.exists():
        write_bundle(active_path, bundle)
    return arena_summary


if __name__ == "__main__":
    result = train_and_evaluate()
    print(
        f"Training complete. Champion: {result['champion_name']} "
        f"({result['champion_version']}) | PR-AUC={result['models'][0]['pr_auc']}"
    )
