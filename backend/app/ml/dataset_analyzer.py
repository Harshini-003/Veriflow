"""Universal CSV dataset profiler, standard batch scorer, custom auto-trainer, and unlabeled anomaly engine."""

from __future__ import annotations

import csv
import io
import re
import uuid
from typing import Any
import mlflow
import numpy as np
import pandas as pd
import shap
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

from app.core.config import get_settings
from app.ml.data_pipeline import (
    engineer_features,
    generate_synthetic_transactions,
)
from app.ml.predictor import get_predictor
from app.ml.shap_explainer import humanize_feature_name
from app.ml.train_compare import score_isolation_forest


MAX_CSV_BYTES = 10 * 1024 * 1024
MAX_ROWS = 5000
MAX_COLUMNS = 80
REQUIRED_INFERENCE_COLUMNS = {
    "amount", "merchant_category", "device_type", "card_present", "country_mismatch",
    "hour_of_day", "is_weekend", "tx_count_1h", "tx_count_24h",
    "distance_from_home_km", "account_age_days",
}
TARGET_CANDIDATES = {
    "is_fraud",
    "isfraud",
    "fraud",
    "class",
    "target",
    "label",
    "anomaly",
    "is_anomaly",
}


def read_csv_bytes(raw_bytes: bytes) -> pd.DataFrame:
    """Parse uploaded CSV bytes safely with UTF-8 / Latin-1 fallback."""
    if len(raw_bytes) > MAX_CSV_BYTES:
        raise ValueError("Uploaded CSV exceeds the 10 MB limit.")
    if not raw_bytes.strip() or b"\x00" in raw_bytes:
        raise ValueError("Upload a non-empty text CSV file.")
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")

    try:
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        header = next(reader, [])
        if not 2 <= len(header) <= MAX_COLUMNS:
            raise ValueError("CSV must contain between 2 and 80 columns.")
        normalized = [column.strip().casefold() for column in header]
        if any(not column or len(column) > 64 for column in normalized) or len(set(normalized)) != len(header):
            raise ValueError("CSV column names must be unique and contain 1 to 64 characters.")
        rows = []
        for row in reader:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"CSV row {reader.line_num} does not match the header.")
            if any(len(value) > 4096 for value in row):
                raise ValueError("CSV fields must contain at most 4096 characters.")
            rows.append(row)
            if len(rows) > MAX_ROWS:
                raise ValueError("CSV supports at most 5000 data rows.")
        if len(rows) < 2:
            raise ValueError("CSV must contain at least 2 data rows.")
        return pd.read_csv(io.StringIO(text)).replace([np.inf, -np.inf], np.nan)
    except (csv.Error, pd.errors.ParserError):
        raise ValueError("The uploaded CSV could not be parsed.") from None


def _is_id_or_timestamp(col_name: str, series: pd.Series) -> bool:
    lower = col_name.lower()
    if re.search(r"(^id$|_id$|uuid|timestamp|created_at|datetime|date$|time$)", lower):
        if pd.api.types.is_numeric_dtype(series) and lower in {"time", "transactiondt"}:
            return False
        return True
    if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
        nunique = series.dropna().nunique()
        if len(series) >= 15 and nunique / max(len(series), 1) > 0.88:
            return True
    return False


def profile_dataframe(df: pd.DataFrame) -> dict[str, Any]:
    """Auto-profile column types, missing %, standard schema compatibility, and target candidates."""
    columns_info: list[dict[str, Any]] = []
    target_candidates: list[str] = []

    for col in df.columns:
        ser = df[col]
        missing_pct = round(float(ser.isna().mean() * 100.0), 2)
        nunique = int(ser.dropna().nunique())
        lower = str(col).strip().lower()

        if lower in TARGET_CANDIDATES and 2 <= nunique <= 3:
            target_candidates.append(str(col))

        if _is_id_or_timestamp(str(col), ser):
            kind = "timestamp_or_id"
        elif pd.api.types.is_numeric_dtype(ser) or pd.api.types.is_bool_dtype(ser):
            kind = "numeric"
        else:
            kind = "categorical"

        columns_info.append(
            {
                "name": str(col),
                "kind": kind,
                "missing_pct": missing_pct,
                "unique_count": nunique,
                "sample_values": [str(v) for v in ser.dropna().head(3).tolist()],
            }
        )

    standard_schema_match = "canonical_unlabeled" if REQUIRED_INFERENCE_COLUMNS <= set(df) else None

    recommended_mode = (
        "standard_batch"
        if standard_schema_match is not None
        else ("custom_supervised" if target_candidates else "unlabeled_anomaly")
    )

    preview_df = df.head(10).astype(object)
    preview_rows = preview_df.where(pd.notna(preview_df), None).to_dict(orient="records")

    label_distribution = None
    if target_candidates:
        try:
            labels = _extract_binary_target(df[target_candidates[0]])
            positives = int(labels.sum())
            label_distribution = {"positive": positives, "negative": int(len(labels) - positives)}
        except ValueError:
            pass

    return {
        "label_distribution": label_distribution,
        "row_count": int(len(df)),
        "duplicate_count": int(df.duplicated().sum()),
        "column_count": int(len(df.columns)),
        "columns": columns_info,
        "target_candidates": target_candidates,
        "detected_target": target_candidates[0] if target_candidates else None,
        "standard_schema_match": standard_schema_match,
        "recommended_mode": recommended_mode,
        "preview_rows": preview_rows,
    }


def _extract_binary_target(series: pd.Series) -> np.ndarray:
    if series.isna().any():
        raise ValueError("The binary target contains missing labels.")
    if pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        if set(series.unique()) != {0, 1}:
            raise ValueError("Numeric labels must contain both 0 and 1.")
        return series.to_numpy(dtype=int)
    labels = series.astype(str).str.strip().str.lower()
    positive = {"1", "true", "yes", "fraud", "anomaly", "suspicious", "positive"}
    negative = {"0", "false", "no", "legitimate", "normal", "negative", "non_fraud", "non-fraud"}
    if not set(labels.unique()) <= positive | negative:
        raise ValueError("Use recognized binary fraud and legitimate labels.")
    mapped = labels.isin(positive).astype(int)
    if mapped.nunique() != 2:
        raise ValueError("The target must contain both label classes.")
    return mapped.to_numpy()


def _detect_amount_column(df: pd.DataFrame) -> str | None:
    preferred = ["amount", "transactionamt", "subtotal_usd", "total_amount", "total", "price", "value", "refund_amount_usd"]
    lower_map = {str(c).lower(): str(c) for c in df.columns}
    for cand in preferred:
        if cand in lower_map and pd.api.types.is_numeric_dtype(df[lower_map[cand]]):
            return lower_map[cand]
    for c in df.columns:
        if "amount" in str(c).lower() and pd.api.types.is_numeric_dtype(df[c]):
            return str(c)
    return None


def _detect_id_column(df: pd.DataFrame) -> str | None:
    for c in df.columns:
        if re.search(r"(transaction_id|invoice_id|tx_id|^id$|_id$)", str(c).lower()):
            return str(c)
    return None


def _build_histogram(scores: np.ndarray) -> list[dict[str, Any]]:
    edges = np.linspace(0, 100, 11)
    counts, _ = np.histogram(np.clip(scores, 0, 100), bins=edges)
    return [
        {"bin_label": f"{int(edges[i])}-{int(edges[i + 1])}", "count": int(counts[i])}
        for i in range(len(counts))
    ]


def _extract_shap_matrix(values: Any) -> np.ndarray:
    if isinstance(values, list):
        arr = np.asarray(values[1] if len(values) > 1 else values[0], dtype=float)
    elif hasattr(values, "values"):
        arr = np.asarray(values.values, dtype=float)
    else:
        arr = np.asarray(values, dtype=float)
    if arr.ndim == 3:
        arr = arr[:, :, 1]
    return arr


def _batch_row_drivers(
    shap_row: np.ndarray,
    feature_names: list[str],
    display_row: dict[str, Any],
    top_k: int = 6,
) -> list[dict[str, Any]]:
    order = np.argsort(np.abs(shap_row))[::-1][:top_k]
    drivers: list[dict[str, Any]] = []
    for idx in order:
        fname = feature_names[int(idx)]
        s_val = float(shap_row[int(idx)])
        raw_val = display_row.get(fname, "—")
        if isinstance(raw_val, (float, np.floating)):
            raw_val = round(float(raw_val), 3)
        elif isinstance(raw_val, (int, np.integer)):
            raw_val = int(raw_val)
        drivers.append(
            {
                "feature": fname,
                "label": humanize_feature_name(fname),
                "shap_value": round(s_val, 4),
                "direction": "increases_risk" if s_val >= 0 else "decreases_risk",
                "feature_value": raw_val if raw_val is not None else "N/A",
            }
        )
    return drivers


def _compose_batch_narrative(score: float, decision: str, drivers: list[dict[str, Any]]) -> str:
    pos = [d for d in drivers if d["shap_value"] > 0][:3]
    neg = [d for d in drivers if d["shap_value"] < 0][:1]
    msg = f"Decision: {decision} ({score:.1f}/100)."
    if pos:
        msg += " Key drivers: " + ", ".join(f"{d['label']} ({d['feature_value']}, {d['shap_value']:+.3f})" for d in pos) + "."
    if neg:
        msg += " Mitigating: " + ", ".join(f"{d['label']} ({d['feature_value']}, {d['shap_value']:+.3f})" for d in neg) + "."
    return msg


def _validate_inference_rows(df: pd.DataFrame) -> pd.DataFrame:
    from pydantic import ValidationError
    from app.api.schemas import TransactionRequest

    validated = []
    for index, row in enumerate(df.astype(object).where(df.notna(), None).to_dict("records"), start=1):
        try:
            validated.append(TransactionRequest.model_validate(row).model_dump())
        except ValidationError as exc:
            fields = ", ".join(sorted({str(error["loc"][0]) for error in exc.errors()}))
            raise ValueError(f"Data row {index} has missing or invalid fields: {fields}.") from None
    return pd.DataFrame(validated)


def analyze_uploaded_csv(
    raw_bytes: bytes,
    filename: str,
    mode: str = "auto",
    target_column: str | None = None,
    medium_threshold: float = 40.0,
    high_threshold: float = 70.0,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Execute Standard Batch Scoring, Custom Supervised Auto-Train, or Unlabeled Anomaly Detection."""
    settings = get_settings()
    batches_dir = settings.data_processed_dir / "batches"
    batches_dir.mkdir(parents=True, exist_ok=True)

    df = read_csv_bytes(raw_bytes)
    profile = profile_dataframe(df)
    batch_id = f"BATCH-{uuid.uuid4().hex[:10].upper()}"

    if mode not in {"auto", "standard_batch", "custom_supervised", "unlabeled_anomaly"}:
        raise ValueError("Unrecognized CSV analysis mode.")
    if target_column and target_column not in df.columns:
        raise ValueError("Select a target column present in the CSV.")
    resolved_target = target_column if (target_column and target_column in df.columns) else profile["detected_target"]
    resolved_mode = mode
    if resolved_mode == "auto":
        if profile["standard_schema_match"] is not None and not (
            target_column and target_column != profile["detected_target"]
        ):
            resolved_mode = "standard_batch"
        elif resolved_target is not None:
            resolved_mode = "custom_supervised"
        else:
            resolved_mode = "unlabeled_anomaly"

    if resolved_mode == "standard_batch" and profile["standard_schema_match"] is None:
        missing = ", ".join(sorted(REQUIRED_INFERENCE_COLUMNS - set(df)))
        raise ValueError(f"Champion scoring requires all canonical fields. Missing: {missing}.")
    if resolved_mode == "custom_supervised" and resolved_target is None:
        raise ValueError("Select a binary target column for supervised analysis.")

    id_col = _detect_id_column(df)
    amt_col = _detect_amount_column(df)

    # ------------------------------------------------------------------
    # PATH 1: Standard Schema Match -> Active Champion Batch Scoring
    # ------------------------------------------------------------------
    if resolved_mode == "standard_batch":
        predictor = get_predictor()
        bundle = predictor.ensure_loaded()
        canonical_df = _validate_inference_rows(df)
        eng_df = engineer_features(canonical_df)
        x_t = bundle["preprocessor"].transform(eng_df)
        feature_names = bundle["feature_names"]
        estimator = bundle["estimator"]
        model_key = bundle["model_key"]

        if model_key == "isolation_forest":
            bounds = bundle["isolation_bounds"]
            probs = score_isolation_forest(estimator, x_t, bounds["ref_min"], bounds["ref_max"])
            shap_matrix = _anomaly_deviation_matrix(x_t)
        else:
            probs = np.clip(estimator.predict_proba(x_t)[:, 1], 0.0, 1.0)
            if model_key in {"xgboost", "random_forest"}:
                explainer = shap.TreeExplainer(estimator)
                shap_matrix = _extract_shap_matrix(explainer.shap_values(x_t))
            else:
                explainer = shap.LinearExplainer(estimator, bundle["background_sample"][:60])
                shap_matrix = _extract_shap_matrix(explainer.shap_values(x_t))

        scores = np.round(probs * 100.0, 2)
        decisions = [
            "BLOCK" if s >= high_threshold else "REVIEW" if s >= medium_threshold else "APPROVE"
            for s in scores
        ]
        tiers = ["HIGH" if s >= high_threshold else "MEDIUM" if s >= medium_threshold else "LOW" for s in scores]
        model_used = f"{bundle['display_name']} ({bundle['model_version']})"
        eval_metrics = None
        if resolved_target and resolved_target in df.columns:
            y_true = _extract_binary_target(df[resolved_target])
            if len(np.unique(y_true)) == 2:
                eval_metrics = _binary_metrics(y_true, probs)

        global_drivers = _global_drivers_from_matrix(shap_matrix, feature_names)

    # ------------------------------------------------------------------
    # PATH 2A: Custom Domain CSV WITH Target Label -> Auto-Train + SHAP
    # ------------------------------------------------------------------
    elif resolved_mode == "custom_supervised" and resolved_target is not None:
        y = _extract_binary_target(df[resolved_target])
        if len(np.unique(y)) < 2:
            raise ValueError(f"Selected target column '{resolved_target}' has fewer than 2 classes.")

        feat_df, num_cols, cat_cols = _select_tabular_features(df, exclude_cols={resolved_target})
        if not num_cols and not cat_cols:
            raise ValueError("No usable numeric or categorical feature columns found for training.")

        pre = _build_dynamic_preprocessor(num_cols, cat_cols)
        can_stratify = min(np.bincount(y)) >= 2 and len(df) >= 12
        if can_stratify:
            x_tr, x_te, y_tr, y_te = train_test_split(feat_df, y, test_size=0.25, stratify=y, random_state=42)
        else:
            x_tr, x_te, y_tr, y_te = feat_df, feat_df, y, y

        x_tr_t = pre.fit_transform(x_tr)
        x_te_t = pre.transform(x_te)
        x_all_t = pre.transform(feat_df)
        feature_names = [str(f) for f in pre.get_feature_names_out()]

        pos_count = max(int((y_tr == 1).sum()), 1)
        neg_count = max(int((y_tr == 0).sum()), 1)
        scale_pos = min(float(neg_count / pos_count), 25.0)

        if len(df) >= 20:
            clf = XGBClassifier(
                n_estimators=100,
                max_depth=4,
                learning_rate=0.1,
                scale_pos_weight=scale_pos,
                eval_metric="logloss",
                random_state=42,
                n_jobs=-1,
            )
            model_used = "Custom Auto-XGBoost"
        else:
            clf = RandomForestClassifier(
                n_estimators=60,
                max_depth=6,
                class_weight="balanced",
                random_state=42,
            )
            model_used = "Custom Auto-RandomForest"

        clf.fit(x_tr_t, y_tr)
        te_probs = np.clip(clf.predict_proba(x_te_t)[:, 1], 0.0, 1.0)
        eval_metrics = _binary_metrics(y_te, te_probs)

        mlflow.set_tracking_uri(settings.mlflow_uri)
        mlflow.set_experiment(settings.mlflow_experiment_name)
        with mlflow.start_run(run_name=f"custom_csv_{batch_id}"):
            mlflow.set_tag("batch_id", batch_id)
            mlflow.set_tag("filename", filename)
            mlflow.set_tag("execution_mode", "custom_supervised")
            mlflow.log_params({"rows": len(df), "target": resolved_target, "model_used": model_used})
            mlflow.log_metrics({k: v for k, v in eval_metrics.items() if isinstance(v, (int, float))})

        probs = np.clip(clf.predict_proba(x_all_t)[:, 1], 0.0, 1.0)
        scores = np.round(probs * 100.0, 2)
        decisions = [
            "BLOCK" if s >= high_threshold else "REVIEW" if s >= medium_threshold else "APPROVE"
            for s in scores
        ]
        tiers = ["HIGH" if s >= high_threshold else "MEDIUM" if s >= medium_threshold else "LOW" for s in scores]

        explainer = shap.TreeExplainer(clf)
        shap_matrix = _extract_shap_matrix(explainer.shap_values(x_all_t))
        global_drivers = _global_drivers_from_matrix(shap_matrix, feature_names)
        eng_df = feat_df

    # ------------------------------------------------------------------
    # PATH 2B: Unlabeled Custom CSV -> Isolation Forest Anomaly Engine
    # ------------------------------------------------------------------
    else:
        resolved_mode = "unlabeled_anomaly"
        feat_df, num_cols, cat_cols = _select_tabular_features(df, exclude_cols=set())
        if not num_cols and not cat_cols:
            raise ValueError("No usable numeric or categorical features found for anomaly detection.")

        pre = _build_dynamic_preprocessor(num_cols, cat_cols)
        x_all_t = pre.fit_transform(feat_df)
        feature_names = [str(f) for f in pre.get_feature_names_out()]

        iso = IsolationForest(n_estimators=120, contamination=0.08, random_state=42, n_jobs=-1)
        iso.fit(x_all_t)
        raw_anom = -iso.decision_function(x_all_t)
        ref_min = float(np.percentile(raw_anom, 2))
        ref_max = float(np.percentile(raw_anom, 99))
        span = max(ref_max - ref_min, 1e-6)
        probs = np.clip((raw_anom - ref_min) / span, 0.0, 1.0)
        scores = np.round(probs * 100.0, 2)

        decisions = ["SUSPICIOUS" if s >= 65.0 else "NORMAL" for s in scores]
        tiers = ["HIGH" if s >= 70.0 else "MEDIUM" if s >= 45.0 else "LOW" for s in scores]
        model_used = "Isolation Forest (Unsupervised)"
        eval_metrics = None

        # Directional deviation attribution scaled by row anomaly score
        shap_matrix = _anomaly_deviation_matrix(x_all_t, row_scale=probs)
        global_drivers = _global_drivers_from_matrix(shap_matrix, feature_names)
        eng_df = feat_df

    # ------------------------------------------------------------------
    # Assemble Row Payloads, Export Scored CSV, and Return Batch Summary
    # ------------------------------------------------------------------
    row_records: list[dict[str, Any]] = []
    export_df = df.copy()
    export_df["veriflow_risk_score"] = scores
    export_df["veriflow_decision"] = decisions
    export_df["veriflow_risk_tier"] = tiers

    top_reasons: list[str] = []
    for idx in range(len(df)):
        raw_row = df.iloc[idx].where(pd.notna(df.iloc[idx]), None).to_dict()
        eng_row = eng_df.iloc[idx].where(pd.notna(eng_df.iloc[idx]), None).to_dict()
        drivers = _batch_row_drivers(shap_matrix[idx], feature_names, eng_row, top_k=6)
        narrative = _compose_batch_narrative(float(scores[idx]), decisions[idx], drivers)
        top_reasons.append(narrative)

        row_id = str(raw_row[id_col]) if id_col and raw_row.get(id_col) is not None else f"ROW-{idx + 1}"
        amt_val = (
            float(raw_row[amt_col])
            if amt_col and raw_row.get(amt_col) is not None
            else None
        )
        row_records.append(
            {
                "row_index": idx,
                "row_identifier": row_id,
                "amount_value": amt_val,
                "risk_score": float(scores[idx]),
                "decision": decisions[idx],
                "risk_tier": tiers[idx],
                "row_payload": _json_safe_dict(raw_row),
                "top_drivers": drivers,
                "plain_english_explanation": narrative,
            }
        )

    export_df["veriflow_explanation"] = top_reasons
    scored_csv_path = batches_dir / f"{batch_id}.csv"
    def spreadsheet_safe(value: Any) -> Any:
        if isinstance(value, str) and (value.lstrip().startswith(("=", "+", "-", "@")) or
                                       value.startswith(("\t", "\r", "\n"))):
            return "'" + value
        return value

    export_df.rename(columns=spreadsheet_safe).map(spreadsheet_safe).to_csv(scored_csv_path, index=False)

    # Sort descending by risk score for immediate analyst triage
    row_records.sort(key=lambda r: r["risk_score"], reverse=True)
    flagged = [r for r in row_records if r["risk_tier"] in {"HIGH", "MEDIUM"} or r["decision"] in {"BLOCK", "REVIEW", "SUSPICIOUS"}]
    max_amount = max((r["amount_value"] for r in flagged if r["amount_value"] is not None), default=0.0)

    batch_summary = {
        "batch_id": batch_id,
        "filename": filename,
        "execution_mode": resolved_mode,
        "row_count": int(len(df)),
        "flagged_count": int(sum(1 for r in row_records if r["decision"] in {"BLOCK", "SUSPICIOUS"})),
        "review_count": int(sum(1 for r in row_records if r["decision"] == "REVIEW")),
        "avg_risk_score": round(float(np.mean(scores)), 2),
        "max_risk_score": round(float(np.max(scores)), 2),
        "max_risk_amount": round(float(max_amount), 2),
        "model_used": model_used,
        "target_column": resolved_target if resolved_mode != "unlabeled_anomaly" else None,
        "schema_profile": {k: v for k, v in profile.items() if k != "preview_rows"},
        "metrics": eval_metrics,
        "global_drivers": global_drivers,
        "histogram": _build_histogram(scores),
        "scored_csv_path": str(scored_csv_path),
    }
    return batch_summary, row_records


def _select_tabular_features(df: pd.DataFrame, exclude_cols: set[str]) -> tuple[pd.DataFrame, list[str], list[str]]:
    num_cols: list[str] = []
    cat_cols: list[str] = []
    for col in df.columns:
        if col in exclude_cols or _is_id_or_timestamp(str(col), df[col]):
            continue
        if pd.api.types.is_numeric_dtype(df[col]) or pd.api.types.is_bool_dtype(df[col]):
            num_cols.append(str(col))
        elif df[col].dropna().nunique() <= 35:
            cat_cols.append(str(col))
    return df[num_cols + cat_cols].copy(), num_cols, cat_cols


def _build_dynamic_preprocessor(num_cols: list[str], cat_cols: list[str]) -> ColumnTransformer:
    transformers = []
    if num_cols:
        transformers.append(
            (
                "num",
                Pipeline([("imp", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]),
                num_cols,
            )
        )
    if cat_cols:
        transformers.append(
            (
                "cat",
                Pipeline(
                    [
                        ("imp", SimpleImputer(strategy="most_frequent")),
                        ("ohe", OneHotEncoder(handle_unknown="ignore", max_categories=15, sparse_output=False)),
                    ]
                ),
                cat_cols,
            )
        )
    return ColumnTransformer(transformers=transformers, remainder="drop", verbose_feature_names_out=False)


def _binary_metrics(y_true: np.ndarray, y_prob: np.ndarray) -> dict[str, float]:
    y_pred = (y_prob >= 0.5).astype(int)
    return {
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
    }


def _anomaly_deviation_matrix(x_t: np.ndarray, row_scale: np.ndarray | None = None) -> np.ndarray:
    z = np.abs(np.asarray(x_t, dtype=float))
    # Highlight top deviations per row positively
    row_sums = np.maximum(z.sum(axis=1, keepdims=True), 1e-6)
    norm = z / row_sums
    if row_scale is not None:
        norm = norm * row_scale.reshape(-1, 1)
    return norm


def _global_drivers_from_matrix(matrix: np.ndarray, feature_names: list[str], top_k: int = 10) -> list[dict[str, Any]]:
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


def _json_safe_dict(row: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in row.items():
        if isinstance(v, (np.integer,)):
            out[str(k)] = int(v)
        elif isinstance(v, (np.floating,)):
            out[str(k)] = None if np.isnan(v) else float(v)
        elif isinstance(v, (np.bool_,)):
            out[str(k)] = bool(v)
        else:
            out[str(k)] = v
    return out


def generate_sample_template_csv(template_name: str) -> tuple[str, str]:
    """Generate downloadable sample Credit Card or Retail Billing CSV templates."""
    if template_name == "credit_card":
        df = generate_synthetic_transactions(n_samples=60, fraud_rate=0.15, seed=314)
        sample = pd.concat([df[df["is_fraud"] == 0].head(32), df[df["is_fraud"] == 1].head(8)], ignore_index=True)
        return "veriflow_sample_credit_card.csv", sample.to_csv(index=False)

    if template_name == "retail_billing":
        rng = np.random.default_rng(2026)
        n = 40
        branches = rng.choice(["NYC-Flagship", "CHI-Loop", "SF-Market", "AUS-Domain"], size=n)
        pay_methods = rng.choice(["credit_card", "debit_card", "apple_pay", "cash"], size=n, p=[0.45, 0.30, 0.15, 0.10])
        item_count = rng.integers(1, 18, size=n)
        subtotal = np.round(item_count * rng.uniform(8.5, 28.0, size=n), 2)
        discount_pct = np.round(rng.choice([0.0, 5.0, 10.0], size=n, p=[0.7, 0.2, 0.1]), 1)
        refund_usd = np.zeros(n)
        void_count = np.zeros(n, dtype=int)
        checkout_sec = rng.integers(35, 160, size=n)
        after_hours = np.zeros(n, dtype=int)
        manual_override = np.zeros(n, dtype=int)

        # Inject 5 anomalous cashier/billing events
        for idx in (4, 13, 21, 29, 36):
            subtotal[idx] = float(rng.uniform(780.0, 1950.0))
            discount_pct[idx] = float(rng.uniform(35.0, 65.0))
            refund_usd[idx] = float(rng.uniform(220.0, 680.0))
            void_count[idx] = int(rng.integers(4, 11))
            checkout_sec[idx] = int(rng.integers(8, 18))
            after_hours[idx] = 1
            manual_override[idx] = 1

        retail_df = pd.DataFrame(
            {
                "invoice_id": [f"INV-{5000 + i}" for i in range(n)],
                "cashier_id": [f"CSH-{10 + (i % 6)}" for i in range(n)],
                "store_branch": branches,
                "payment_method": pay_methods,
                "item_count": item_count,
                "subtotal_usd": subtotal,
                "discount_pct": discount_pct,
                "refund_amount_usd": np.round(refund_usd, 2),
                "void_count": void_count,
                "checkout_seconds": checkout_sec,
                "is_after_hours": after_hours,
                "manual_price_override": manual_override,
            }
        )
        return "veriflow_sample_retail_billing.csv", retail_df.to_csv(index=False)

    raise ValueError(f"Unknown template '{template_name}'.")
