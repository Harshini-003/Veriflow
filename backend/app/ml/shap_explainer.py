"""SHAP global summaries and per-transaction plain-English analyst reasoning."""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import IsolationForest


FEATURE_LABELS: dict[str, str] = {
    "amount": "Transaction Amount ($)",
    "log_amount": "Log Transaction Amount",
    "card_present": "Physical Card Present",
    "country_mismatch": "Cross-Border Country Mismatch",
    "hour_of_day": "Transaction Hour (UTC)",
    "hour_sin": "Time-of-Day Cycle (Sin)",
    "hour_cos": "Time-of-Day Cycle (Cos)",
    "is_night_tx": "Late-Night Window (23:00–05:59)",
    "is_weekend": "Weekend Activity",
    "tx_count_1h": "1-Hour Transaction Velocity",
    "tx_count_24h": "24-Hour Transaction Velocity",
    "velocity_ratio_1h_24h": "Burst Velocity Ratio (1h/24h)",
    "amount_per_tx_1h": "Spend Concentration per 1h Tx",
    "distance_from_home_km": "Distance from Home (km)",
    "log_distance_km": "Log Distance from Home",
    "account_age_days": "Account Tenure (Days)",
    "high_risk_device_flag": "High-Risk / Virtual Device",
}


def humanize_feature_name(raw_name: str) -> str:
    """Convert transformed feature name into an analyst-friendly label."""
    if raw_name in FEATURE_LABELS:
        return FEATURE_LABELS[raw_name]
    if raw_name.startswith("merchant_category_"):
        return f"Merchant ({raw_name.replace('merchant_category_', '').replace('_', ' ').title()})"
    if raw_name.startswith("device_type_"):
        return f"Device ({raw_name.replace('device_type_', '').replace('_', ' ').title()})"
    return raw_name.replace("_", " ").title()


def _extract_positive_class_shap(values: Any) -> np.ndarray:
    """Normalize SHAP arrays across TreeExplainer, LinearExplainer, and KernelExplainer."""
    if isinstance(values, list):
        arr = np.asarray(values[1] if len(values) > 1 else values[0], dtype=float)
    elif hasattr(values, "values"):
        arr = np.asarray(values.values, dtype=float)
    else:
        arr = np.asarray(values, dtype=float)

    if arr.ndim == 3:
        arr = arr[:, :, 1]
    elif arr.ndim == 1:
        arr = arr.reshape(1, -1)
    return arr


def _build_explainer(
    estimator: Any,
    background_transformed: np.ndarray,
    model_name: str,
) -> tuple[Any, str]:
    """Build the fastest exact SHAP explainer for the estimator family."""
    bg = background_transformed[: min(80, len(background_transformed))]
    if model_name in {"xgboost", "random_forest"}:
        return shap.TreeExplainer(estimator), "tree"
    if model_name == "logistic_regression":
        return shap.LinearExplainer(estimator, bg), "linear"
    if isinstance(estimator, IsolationForest) or model_name == "isolation_forest":
        def anomaly_fn(x: np.ndarray) -> np.ndarray:
            return -estimator.decision_function(x)

        return shap.KernelExplainer(anomaly_fn, bg[:30]), "kernel"

    def predict_fn(x: np.ndarray) -> np.ndarray:
        return estimator.predict_proba(x)[:, 1]

    return shap.KernelExplainer(predict_fn, bg[:30]), "kernel"


def explain_transaction(
    estimator: Any,
    x_transformed: np.ndarray,
    feature_names: list[str],
    raw_engineered_row: pd.Series | dict[str, Any],
    background_transformed: np.ndarray,
    model_name: str,
    risk_score: float,
    decision: str,
    top_k: int = 8,
) -> dict[str, Any]:
    """Compute per-transaction SHAP risk drivers and plain-English analyst reasoning."""
    explainer, kind = _build_explainer(estimator, background_transformed, model_name)
    row_2d = np.asarray(x_transformed, dtype=float).reshape(1, -1)

    if kind == "kernel":
        raw_shap = explainer.shap_values(row_2d, nsamples=60, silent=True)
        base_value = float(np.atleast_1d(explainer.expected_value)[0])
    else:
        raw_shap = explainer.shap_values(row_2d)
        expected = getattr(explainer, "expected_value", 0.0)
        if isinstance(expected, (list, np.ndarray)):
            flat = np.asarray(expected).ravel()
            base_value = float(flat[1] if len(flat) > 1 else flat[0])
        else:
            base_value = float(expected)

    shap_vec = _extract_positive_class_shap(raw_shap)[0]
    if model_name == "xgboost":
        output_space = "log_odds"
        model_output = float(estimator.predict(row_2d, output_margin=True)[0])
    elif model_name == "logistic_regression":
        output_space = "log_odds"
        model_output = float(estimator.decision_function(row_2d)[0])
    elif model_name == "isolation_forest":
        output_space = "raw_anomaly_score"
        model_output = float(-estimator.decision_function(row_2d)[0])
    else:
        output_space = "probability"
        model_output = float(estimator.predict_proba(row_2d)[0, 1])

    full_output = base_value + float(shap_vec.sum())
    if not np.isclose(full_output, model_output, rtol=1e-4, atol=1e-5):
        raise ValueError("SHAP contributions do not reconstruct the model output.")
    drivers: list[dict[str, Any]] = []

    for idx, fname in enumerate(feature_names):
        s_val = float(shap_vec[idx])
        if fname.startswith("merchant_category_"):
            raw_val = str(raw_engineered_row.get("merchant_category", ""))
            is_active = fname == f"merchant_category_{raw_val}"
            if not is_active and abs(s_val) < 0.03:
                continue
            disp_val: Any = raw_val if is_active else "inactive"
        elif fname.startswith("device_type_"):
            raw_val = str(raw_engineered_row.get("device_type", ""))
            is_active = fname == f"device_type_{raw_val}"
            if not is_active and abs(s_val) < 0.03:
                continue
            disp_val = raw_val if is_active else "inactive"
        else:
            raw_v = raw_engineered_row.get(fname, row_2d[0, idx])
            disp_val = round(float(raw_v), 3) if isinstance(raw_v, (int, float, np.number)) else raw_v

        drivers.append(
            {
                "feature": fname,
                "label": humanize_feature_name(fname),
                "shap_value": round(s_val, 8),
                "abs_impact": abs(s_val),
                "direction": "increases_risk" if s_val >= 0 else "decreases_risk",
                "feature_value": disp_val,
            }
        )

    drivers.sort(key=lambda item: item["abs_impact"], reverse=True)
    top_drivers = [{k: v for k, v in d.items() if k != "abs_impact"} for d in drivers[:top_k]]

    pos_drivers = [d for d in top_drivers if d["shap_value"] > 0.005][:3]
    neg_drivers = [d for d in top_drivers if d["shap_value"] < -0.005][:2]

    return {
        "base_value": round(base_value, 8),
        "model_output": round(model_output, 8),
        "explanation_space": output_space,
        "omitted_contribution": round(full_output - base_value - sum(d["shap_value"] for d in top_drivers), 8),
        "top_drivers": top_drivers,
        "plain_english_explanation": _compose_reasoning(risk_score, decision, pos_drivers, neg_drivers),
    }


def compute_global_shap_summary(
    estimator: Any,
    x_transformed_sample: np.ndarray,
    feature_names: list[str],
    model_name: str,
    top_k: int = 12,
) -> list[dict[str, Any]]:
    """Rank global features by mean absolute SHAP magnitude."""
    sample = np.asarray(x_transformed_sample[: min(250, len(x_transformed_sample))], dtype=float)
    explainer, kind = _build_explainer(estimator, sample, model_name)

    if kind == "kernel":
        raw_shap = explainer.shap_values(sample[: min(40, len(sample))], nsamples=40, silent=True)
    else:
        raw_shap = explainer.shap_values(sample)

    matrix = _extract_positive_class_shap(raw_shap)
    mean_abs = np.mean(np.abs(matrix), axis=0)
    ranking = np.argsort(mean_abs)[::-1][:top_k]

    return [
        {
            "feature": feature_names[int(idx)],
            "label": humanize_feature_name(feature_names[int(idx)]),
            "mean_abs_shap": round(float(mean_abs[int(idx)]), 5),
        }
        for idx in ranking
    ]


def _compose_reasoning(
    risk_score: float,
    decision: str,
    pos_drivers: list[dict[str, Any]],
    neg_drivers: list[dict[str, Any]],
) -> str:
    lead = {
        "BLOCK": f"Decision: BLOCK ({risk_score:.1f}/100) — High fraud likelihood",
        "REVIEW": f"Decision: REVIEW ({risk_score:.1f}/100) — Step-up verification recommended",
        "APPROVE": f"Decision: APPROVE ({risk_score:.1f}/100) — Transaction aligns with legitimate baseline",
    }.get(decision, f"Decision: {decision} ({risk_score:.1f}/100)")

    if pos_drivers:
        pos_str = ", ".join(f"{d['label']} ({d['feature_value']}, {d['shap_value']:+.3f})" for d in pos_drivers)
        msg = f"{lead}. Primary upward risk drivers: {pos_str}."
    else:
        msg = f"{lead}. No material fraud indicators detected."

    if neg_drivers:
        neg_str = ", ".join(f"{d['label']} ({d['feature_value']}, {d['shap_value']:+.3f})" for d in neg_drivers)
        msg += f" Mitigating signals: {neg_str}."
    return msg
