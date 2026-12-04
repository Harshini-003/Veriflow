"""Population Stability Index (PSI) & Kolmogorov-Smirnov (KS) drift detector."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from app.core.config import get_settings
from app.ml.data_pipeline import engineer_features, generate_synthetic_transactions
from app.ml.shap_explainer import humanize_feature_name


def calculate_psi(expected_props: list[float] | np.ndarray, actual_props: list[float] | np.ndarray) -> float:
    """Compute Population Stability Index with epsilon smoothing."""
    exp = np.clip(np.asarray(expected_props, dtype=float), 1e-6, None)
    act = np.clip(np.asarray(actual_props, dtype=float), 1e-6, None)
    exp = exp / exp.sum()
    act = act / act.sum()
    return round(max(float(np.sum((act - exp) * np.log(act / exp))), 0.0), 5)


def evaluate_drift(
    current_df: pd.DataFrame | None = None,
    baseline_path: Path | None = None,
    simulate_shift: str = "none",
    sample_size: int = 800,
    moderate_threshold: float | None = None,
    critical_threshold: float | None = None,
) -> dict[str, Any]:
    """Evaluate feature distribution shift vs training baseline using PSI and KS tests."""
    settings = get_settings()
    mod_th = moderate_threshold if moderate_threshold is not None else settings.psi_moderate_threshold
    crit_th = critical_threshold if critical_threshold is not None else settings.psi_critical_threshold

    b_path = baseline_path or (settings.data_processed_dir / "baseline_stats.json")
    if not b_path.exists():
        raise FileNotFoundError(f"Baseline statistics not found at {b_path}.")

    baseline = json.loads(b_path.read_text(encoding="utf-8"))
    if current_df is None:
        raw_cur = generate_synthetic_transactions(
            n_samples=sample_size,
            fraud_rate=0.025,
            seed=99 if simulate_shift == "none" else 101,
            drift_severity=simulate_shift,
        )
        current_eng = engineer_features(raw_cur)
    elif len(current_df) >= 30:
        current_eng = engineer_features(current_df)
    else:
        current_eng = current_df.iloc[:0]

    feature_reports: list[dict[str, Any]] = []
    psi_values: list[float] = []

    for fname, meta in baseline["features"].items():
        if fname not in current_eng.columns:
            continue
        cur_vals = pd.to_numeric(current_eng[fname], errors="coerce").dropna().to_numpy(dtype=float)
        if len(cur_vals) == 0:
            continue

        ref_sample = np.asarray(meta.get("sample", []), dtype=float)
        if len(ref_sample) > 1:
            ks_res = ks_2samp(ref_sample, cur_vals)
            ks_stat = round(float(ks_res.statistic), 4)
            ks_pvalue = round(float(ks_res.pvalue), 6)
        else:
            ks_stat = 0.0
            ks_pvalue = 1.0

        if meta["kind"] == "discrete":
            vals = meta["values"]
            exp_props = np.asarray(meta["proportions"], dtype=float)
            act_counts = np.array([(cur_vals == v).sum() for v in vals], dtype=float)
            exp_props = np.append(exp_props, 0.0)
            act_counts = np.append(act_counts, len(cur_vals) - act_counts.sum())
            act_props = act_counts / max(act_counts.sum(), 1.0)
            bin_labels = [str(v) for v in vals] + ["Other"]
        else:
            interior = [float(e) for e in meta["interior_edges"]]
            edges = np.array([-np.inf, *interior, np.inf], dtype=float)
            exp_props = np.asarray(meta["proportions"], dtype=float)
            act_counts, _ = np.histogram(cur_vals, bins=edges)
            act_props = act_counts / max(act_counts.sum(), 1.0)
            bin_labels = _format_bin_labels(interior, meta.get("min", 0.0), meta.get("max", 1.0))

        psi = calculate_psi(exp_props, act_props)
        psi_values.append(psi)
        feat_status = "CRITICAL" if psi >= crit_th else "MODERATE" if psi >= mod_th else "STABLE"

        feature_reports.append(
            {
                "feature": fname,
                "label": humanize_feature_name(fname),
                "psi": psi,
                "ks_statistic": ks_stat,
                "ks_pvalue": ks_pvalue,
                "ks_drift": bool(ks_pvalue < settings.ks_alpha),
                "status": feat_status,
                "baseline_mean": round(float(meta.get("mean", 0.0)), 3),
                "current_mean": round(float(np.mean(cur_vals)), 3),
                "bin_labels": bin_labels,
                "baseline_pct": [round(float(p * 100.0), 2) for p in exp_props],
                "current_pct": [round(float(p * 100.0), 2) for p in act_props],
            }
        )

    feature_reports.sort(key=lambda r: r["psi"], reverse=True)
    overall_psi = round(float(np.mean(psi_values)) if psi_values else 0.0, 5)
    max_psi = round(float(np.max(psi_values)) if psi_values else 0.0, 5)
    max_feature = feature_reports[0]["feature"] if feature_reports else "none"
    status_level = "INSUFFICIENT_DATA" if not feature_reports else "CRITICAL" if max_psi >= crit_th else "MODERATE" if max_psi >= mod_th else "STABLE"

    return {
        "sample_size": int(len(current_df) if current_df is not None else len(current_eng)),
        "reference_size": int(baseline.get("n_reference", 0)),
        "simulate_shift": simulate_shift,
        "overall_psi": overall_psi,
        "max_psi": max_psi,
        "max_psi_feature": max_feature,
        "drift_detected": bool(max_psi >= crit_th),
        "status_level": status_level,
        "thresholds": {
            "moderate_psi": mod_th,
            "critical_psi": crit_th,
            "ks_alpha": settings.ks_alpha,
        },
        "features": feature_reports,
    }


def _format_bin_labels(interior_edges: list[float], min_val: float, max_val: float) -> list[str]:
    bounds = [min_val, *interior_edges, max_val]
    labels = []
    for i in range(len(bounds) - 1):
        lo, hi = bounds[i], bounds[i + 1]
        if abs(hi) >= 100 or abs(lo) >= 100:
            labels.append(f"{lo:.0f}-{hi:.0f}")
        else:
            labels.append(f"{lo:.2f}-{hi:.2f}")
    return labels
