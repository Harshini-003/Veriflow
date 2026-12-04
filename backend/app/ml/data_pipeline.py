"""Synthetic fraud generator, Kaggle CC / IEEE-CIS adapters, and leakage-free preprocessing."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.core.config import get_settings


MERCHANT_CATEGORIES = [
    "grocery",
    "retail",
    "dining",
    "travel",
    "electronics",
    "crypto_exchange",
    "digital_goods",
    "utilities",
]

DEVICE_TYPES = ["mobile_ios", "mobile_android", "web_desktop", "pos_terminal", "emulator"]

ENGINEERED_NUMERIC_FEATURES = [
    "amount",
    "log_amount",
    "card_present",
    "country_mismatch",
    "hour_of_day",
    "hour_sin",
    "hour_cos",
    "is_night_tx",
    "is_weekend",
    "tx_count_1h",
    "tx_count_24h",
    "velocity_ratio_1h_24h",
    "amount_per_tx_1h",
    "distance_from_home_km",
    "log_distance_km",
    "account_age_days",
    "high_risk_device_flag",
]

CATEGORICAL_FEATURES = ["merchant_category", "device_type"]

DRIFT_MONITORED_FEATURES = [
    "amount",
    "log_amount",
    "hour_of_day",
    "tx_count_1h",
    "tx_count_24h",
    "distance_from_home_km",
    "account_age_days",
    "country_mismatch",
]


def _normalized_probs(weights: list[float]) -> np.ndarray:
    arr = np.asarray(weights, dtype=float)
    return arr / arr.sum()


def generate_synthetic_transactions(
    n_samples: int = 15000,
    fraud_rate: float = 0.022,
    seed: int = 42,
    drift_severity: str = "none",
) -> pd.DataFrame:
    """Generate realistic imbalanced financial transactions modeled on Credit Card / IEEE-CIS."""
    if n_samples < 50:
        raise ValueError("n_samples must be at least 50.")
    if not (0.001 <= fraud_rate <= 0.5):
        raise ValueError("fraud_rate must be between 0.001 and 0.5.")
    if drift_severity not in {"none", "moderate", "severe"}:
        raise ValueError("drift_severity must be 'none', 'moderate', or 'severe'.")

    rng = np.random.default_rng(seed)
    n_fraud = max(1, int(round(n_samples * fraud_rate)))
    n_legit = n_samples - n_fraud

    legit_amount = np.clip(rng.lognormal(mean=4.0, sigma=1.05, size=n_legit), 1.5, 6500.0)
    legit_hours = rng.choice(
        np.arange(24),
        size=n_legit,
        p=_normalized_probs([
            0.018, 0.012, 0.010, 0.010, 0.012, 0.018,
            0.032, 0.048, 0.062, 0.068, 0.070, 0.070,
            0.072, 0.068, 0.066, 0.064, 0.062, 0.063,
            0.060, 0.055, 0.045, 0.035, 0.025, 0.022,
        ]),
    )
    legit_merchant = rng.choice(
        MERCHANT_CATEGORIES,
        size=n_legit,
        p=[0.22, 0.21, 0.17, 0.11, 0.10, 0.03, 0.07, 0.09],
    )
    legit_device = rng.choice(DEVICE_TYPES, size=n_legit, p=[0.31, 0.29, 0.23, 0.15, 0.02])
    legit_card_present = np.where(rng.random(n_legit) < 0.35, 1, (legit_device == "pos_terminal").astype(int))
    legit_country_mismatch = (rng.random(n_legit) < 0.065).astype(int)
    legit_tx_1h = rng.poisson(lam=1.4, size=n_legit) + 1
    legit_tx_24h = legit_tx_1h + rng.poisson(lam=3.0, size=n_legit)
    legit_distance = np.clip(rng.exponential(scale=45.0, size=n_legit), 0.1, 3200.0)

    traveler_mask = rng.random(n_legit) < 0.07
    legit_distance[traveler_mask] = rng.uniform(350.0, 4500.0, size=traveler_mask.sum())
    legit_country_mismatch[traveler_mask] = (rng.random(traveler_mask.sum()) < 0.55).astype(int)
    legit_account_age = rng.integers(25, 3650, size=n_legit)

    typology = rng.choice(
        ["high_value_night", "velocity_attack", "geo_takeover", "stealth_cnp"],
        size=n_fraud,
        p=[0.32, 0.30, 0.23, 0.15],
    )
    fraud_amount = np.empty(n_fraud)
    fraud_hours = np.empty(n_fraud, dtype=int)
    fraud_merchant = np.empty(n_fraud, dtype=object)
    fraud_device = np.empty(n_fraud, dtype=object)
    fraud_card_present = np.zeros(n_fraud, dtype=int)
    fraud_country_mismatch = np.zeros(n_fraud, dtype=int)
    fraud_tx_1h = np.empty(n_fraud, dtype=int)
    fraud_tx_24h = np.empty(n_fraud, dtype=int)
    fraud_distance = np.empty(n_fraud)
    fraud_account_age = np.empty(n_fraud, dtype=int)

    for i, kind in enumerate(typology):
        if kind == "high_value_night":
            fraud_amount[i] = float(np.clip(rng.lognormal(mean=6.9, sigma=0.65), 180.0, 9800.0))
            fraud_hours[i] = int(rng.choice([0, 1, 2, 3, 4, 5, 22, 23]))
            fraud_merchant[i] = rng.choice(["electronics", "crypto_exchange", "travel", "digital_goods"])
            fraud_device[i] = rng.choice(["web_desktop", "mobile_android", "emulator"], p=[0.45, 0.35, 0.20])
            fraud_card_present[i] = int(rng.random() < 0.08)
            fraud_country_mismatch[i] = int(rng.random() < 0.65)
            fraud_tx_1h[i] = int(rng.integers(1, 6))
            fraud_tx_24h[i] = fraud_tx_1h[i] + int(rng.integers(1, 9))
            fraud_distance[i] = float(np.clip(rng.exponential(scale=360.0) + 15.0, 5.0, 6000.0))
            fraud_account_age[i] = int(rng.integers(5, 1400))
        elif kind == "velocity_attack":
            fraud_amount[i] = float(np.clip(rng.lognormal(mean=5.1, sigma=0.75), 25.0, 2500.0))
            fraud_hours[i] = int(rng.integers(0, 24))
            fraud_merchant[i] = rng.choice(["digital_goods", "crypto_exchange", "retail", "electronics"])
            fraud_device[i] = rng.choice(["emulator", "web_desktop", "mobile_android"], p=[0.40, 0.35, 0.25])
            fraud_card_present[i] = 0
            fraud_country_mismatch[i] = int(rng.random() < 0.45)
            fraud_tx_1h[i] = int(rng.integers(5, 20))
            fraud_tx_24h[i] = fraud_tx_1h[i] + int(rng.integers(3, 28))
            fraud_distance[i] = float(np.clip(rng.exponential(scale=160.0), 2.0, 3500.0))
            fraud_account_age[i] = int(rng.integers(1, 700))
        elif kind == "geo_takeover":
            fraud_amount[i] = float(np.clip(rng.lognormal(mean=6.0, sigma=0.75), 90.0, 6500.0))
            fraud_hours[i] = int(rng.choice([0, 1, 2, 3, 4, 5, 19, 20, 21, 22, 23]))
            fraud_merchant[i] = rng.choice(["travel", "electronics", "crypto_exchange", "retail"])
            fraud_device[i] = rng.choice(["web_desktop", "mobile_ios", "emulator"], p=[0.48, 0.27, 0.25])
            fraud_card_present[i] = int(rng.random() < 0.12)
            fraud_country_mismatch[i] = int(rng.random() < 0.85)
            fraud_tx_1h[i] = int(rng.integers(2, 8))
            fraud_tx_24h[i] = fraud_tx_1h[i] + int(rng.integers(2, 12))
            fraud_distance[i] = float(np.clip(rng.uniform(250.0, 7500.0), 250.0, 9000.0))
            fraud_account_age[i] = int(rng.integers(10, 1800))
        else:
            fraud_amount[i] = float(np.clip(rng.lognormal(mean=4.6, sigma=0.6), 18.0, 950.0))
            fraud_hours[i] = int(rng.integers(8, 22))
            fraud_merchant[i] = rng.choice(["digital_goods", "retail", "electronics"])
            fraud_device[i] = rng.choice(["web_desktop", "mobile_android", "mobile_ios"], p=[0.50, 0.30, 0.20])
            fraud_card_present[i] = 0
            fraud_country_mismatch[i] = int(rng.random() < 0.35)
            fraud_tx_1h[i] = int(rng.integers(2, 6))
            fraud_tx_24h[i] = fraud_tx_1h[i] + int(rng.integers(2, 10))
            fraud_distance[i] = float(np.clip(rng.exponential(scale=120.0), 3.0, 1500.0))
            fraud_account_age[i] = int(rng.integers(3, 180))

    amount = np.concatenate([legit_amount, fraud_amount])
    hour_of_day = np.concatenate([legit_hours, fraud_hours])
    merchant_category = np.concatenate([legit_merchant, fraud_merchant])
    device_type = np.concatenate([legit_device, fraud_device])
    card_present = np.concatenate([legit_card_present, fraud_card_present])
    country_mismatch = np.concatenate([legit_country_mismatch, fraud_country_mismatch])
    tx_count_1h = np.concatenate([legit_tx_1h, fraud_tx_1h])
    tx_count_24h = np.concatenate([legit_tx_24h, fraud_tx_24h])
    distance_from_home_km = np.concatenate([legit_distance, fraud_distance])
    account_age_days = np.concatenate([legit_account_age, fraud_account_age])
    is_fraud = np.concatenate([np.zeros(n_legit, dtype=int), np.ones(n_fraud, dtype=int)])

    if drift_severity == "moderate":
        amount = amount * rng.normal(1.25, 0.12, size=n_samples)
        tx_count_1h = np.clip(tx_count_1h + rng.poisson(0.8, size=n_samples), 1, 50)
        distance_from_home_km = distance_from_home_km * rng.uniform(1.15, 1.5, size=n_samples)
    elif drift_severity == "severe":
        amount = amount * rng.normal(1.85, 0.25, size=n_samples)
        tx_count_1h = np.clip(tx_count_1h + rng.poisson(2.6, size=n_samples), 1, 60)
        distance_from_home_km = distance_from_home_km * rng.uniform(1.8, 3.2, size=n_samples)
        country_mismatch = np.where(rng.random(n_samples) < 0.28, 1, country_mismatch)

    order = rng.permutation(n_samples)
    base_dt = datetime(2026, 11, 1, 0, 0, tzinfo=timezone.utc)
    day_offsets = rng.integers(0, 30, size=n_samples)
    minute_offsets = rng.integers(0, 60, size=n_samples)

    timestamps = [
        (base_dt + timedelta(days=int(day_offsets[idx]), hours=int(hour_of_day[idx]), minutes=int(minute_offsets[idx]))).isoformat()
        for idx in order
    ]
    is_weekend = np.array([1 if (day_offsets[idx] % 7) in (5, 6) else 0 for idx in order], dtype=int)

    return pd.DataFrame(
        {
            "transaction_id": [f"TXN-{100000 + i}" for i in range(n_samples)],
            "timestamp": timestamps,
            "amount": np.round(np.clip(amount[order], 1.0, 25000.0), 2),
            "merchant_category": merchant_category[order],
            "device_type": device_type[order],
            "card_present": card_present[order].astype(int),
            "country_mismatch": country_mismatch[order].astype(int),
            "hour_of_day": hour_of_day[order].astype(int),
            "is_weekend": is_weekend,
            "tx_count_1h": tx_count_1h[order].astype(int),
            "tx_count_24h": tx_count_24h[order].astype(int),
            "distance_from_home_km": np.round(np.clip(distance_from_home_km[order], 0.1, 15000.0), 2),
            "account_age_days": account_age_days[order].astype(int),
            "is_fraud": is_fraud[order].astype(int),
        }
    )


def detect_schema(df: pd.DataFrame) -> str:
    """Detect canonical Veriflow, Kaggle Credit Card, or IEEE-CIS schemas."""
    cols = set(df.columns)
    if {"amount", "merchant_category", "device_type", "is_fraud"}.issubset(cols):
        return "canonical"
    if {"Time", "Amount", "Class"}.issubset(cols):
        return "kaggle_creditcard"
    if {"TransactionDT", "TransactionAmt", "isFraud"}.issubset(cols):
        return "ieee_cis"
    raise ValueError("Unrecognized schema. Expected canonical Veriflow, Kaggle Credit Card, or IEEE-CIS columns.")


def adapt_to_canonical(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize supported schemas into canonical Veriflow columns."""
    schema = detect_schema(df)
    if schema == "canonical":
        out = df.copy()
        if "transaction_id" not in out.columns:
            out["transaction_id"] = [f"TXN-{i}" for i in range(len(out))]
        return out

    if schema == "kaggle_creditcard":
        n = len(df)
        hours = ((df["Time"].fillna(0).astype(float) // 3600) % 24).astype(int)
        days = ((df["Time"].fillna(0).astype(float) // 86400) % 7).astype(int)
        v_cols = [c for c in df.columns if c.startswith("V")]
        v_mag = np.sqrt((df[v_cols].fillna(0.0) ** 2).mean(axis=1)) if v_cols else pd.Series(np.ones(n))
        return pd.DataFrame(
            {
                "transaction_id": [f"CC-{i}" for i in range(n)],
                "amount": df["Amount"].fillna(0.0).astype(float).clip(lower=0.01),
                "merchant_category": np.where(df["Amount"] > 400, "electronics", "retail"),
                "device_type": np.where(v_mag > 1.8, "web_desktop", "pos_terminal"),
                "card_present": np.where(v_mag > 1.8, 0, 1),
                "country_mismatch": np.where(v_mag > 2.4, 1, 0),
                "hour_of_day": hours,
                "is_weekend": np.isin(days, [5, 6]).astype(int),
                "tx_count_1h": np.clip(np.round(v_mag * 1.5), 1, 25).astype(int),
                "tx_count_24h": np.clip(np.round(v_mag * 3.0), 1, 50).astype(int),
                "distance_from_home_km": np.round(np.clip(v_mag * 35.0, 0.5, 8000.0), 2),
                "account_age_days": np.clip(1000 - np.round(v_mag * 80), 30, 3000).astype(int),
                "is_fraud": df["Class"].astype(int),
            }
        )

    n = len(df)
    dt = df["TransactionDT"].fillna(0).astype(float)
    hours = ((dt // 3600) % 24).astype(int)
    days = ((dt // 86400) % 7).astype(int)
    product_map = {"W": "retail", "C": "digital_goods", "R": "travel", "H": "electronics", "S": "utilities"}
    product_cd = df.get("ProductCD", pd.Series(["W"] * n)).astype(str).map(product_map).fillna("retail")
    device_raw = df.get("DeviceType", pd.Series(["desktop"] * n)).fillna("desktop").astype(str).str.lower()
    device = np.where(device_raw.str.contains("mobile"), "mobile_android", "web_desktop")
    dist1 = pd.to_numeric(df.get("dist1", pd.Series([15.0] * n)), errors="coerce").fillna(15.0)
    c1 = pd.to_numeric(df.get("C1", pd.Series([1.0] * n)), errors="coerce").fillna(1.0)
    d1 = pd.to_numeric(df.get("D1", pd.Series([180.0] * n)), errors="coerce").fillna(180.0)
    addr1 = pd.to_numeric(df.get("addr1", pd.Series([300.0] * n)), errors="coerce").fillna(300.0)
    addr2 = pd.to_numeric(df.get("addr2", pd.Series([87.0] * n)), errors="coerce").fillna(87.0)

    return pd.DataFrame(
        {
            "transaction_id": df.get("TransactionID", pd.Series([f"IEEE-{i}" for i in range(n)])).astype(str),
            "amount": pd.to_numeric(df["TransactionAmt"], errors="coerce").fillna(10.0).clip(lower=0.01),
            "merchant_category": product_cd,
            "device_type": device,
            "card_present": np.where(product_cd == "retail", 1, 0),
            "country_mismatch": np.where((addr2 != 87.0) | (addr1 < 100), 1, 0),
            "hour_of_day": hours,
            "is_weekend": np.isin(days, [5, 6]).astype(int),
            "tx_count_1h": np.clip(np.round(c1), 1, 30).astype(int),
            "tx_count_24h": np.clip(np.round(c1 * 2.0), 1, 60).astype(int),
            "distance_from_home_km": np.round(np.clip(dist1, 0.5, 9000.0), 2),
            "account_age_days": np.clip(np.round(d1), 1, 3650).astype(int),
            "is_fraud": df["isFraud"].astype(int),
        }
    )


def load_or_generate_dataset(
    csv_path: Path | None = None,
    n_samples: int = 15000,
    fraud_rate: float = 0.022,
    seed: int = 42,
    save_raw: bool = True,
) -> pd.DataFrame:
    """Load an external CSV (with schema adaptation) or generate fast synthetic transactions."""
    settings = get_settings()
    settings.ensure_directories()

    if csv_path is not None:
        return adapt_to_canonical(pd.read_csv(csv_path))

    default_raw = settings.data_raw_dir / "transactions_synthetic.csv"
    if default_raw.exists() and n_samples == 15000:
        return adapt_to_canonical(pd.read_csv(default_raw))

    df = generate_synthetic_transactions(n_samples=n_samples, fraud_rate=fraud_rate, seed=seed)
    if save_raw:
        df.to_csv(default_raw, index=False)
    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Stateless row-level feature engineering (zero cross-row leakage)."""
    out = df.copy()
    amount = pd.to_numeric(out["amount"], errors="coerce").fillna(0.0).clip(lower=0.0)
    hour = pd.to_numeric(out["hour_of_day"], errors="coerce").fillna(12.0).clip(0, 23)
    tx_1h = pd.to_numeric(out["tx_count_1h"], errors="coerce").fillna(1.0).clip(lower=1.0)
    tx_24h = np.maximum(
        pd.to_numeric(out["tx_count_24h"], errors="coerce").fillna(1.0).clip(lower=1.0),
        tx_1h,
    )
    distance = pd.to_numeric(out["distance_from_home_km"], errors="coerce").fillna(0.0).clip(lower=0.0)

    out["amount"] = amount
    out["log_amount"] = np.log1p(amount)
    out["hour_of_day"] = hour
    out["hour_sin"] = np.sin(2.0 * np.pi * hour / 24.0)
    out["hour_cos"] = np.cos(2.0 * np.pi * hour / 24.0)
    out["is_night_tx"] = ((hour >= 23) | (hour <= 5)).astype(int)
    out["tx_count_1h"] = tx_1h
    out["tx_count_24h"] = tx_24h
    out["velocity_ratio_1h_24h"] = tx_1h / tx_24h
    out["amount_per_tx_1h"] = amount / tx_1h
    out["distance_from_home_km"] = distance
    out["log_distance_km"] = np.log1p(distance)
    out["high_risk_device_flag"] = out["device_type"].astype(str).isin(["emulator", "web_desktop"]).astype(int)
    return out


def build_preprocessor() -> ColumnTransformer:
    """Unfitted ColumnTransformer for leakage-free numeric scaling & categorical encoding."""
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, ENGINEERED_NUMERIC_FEATURES),
            ("cat", categorical_pipeline, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )


def split_dataset(
    df: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Stratified train/test split prior to any stateful preprocessing."""
    engineered = engineer_features(df)
    feature_cols = ENGINEERED_NUMERIC_FEATURES + CATEGORICAL_FEATURES
    x = engineered[feature_cols].copy()
    y = engineered["is_fraud"].astype(int).copy()
    return train_test_split(x, y, test_size=test_size, stratify=y, random_state=random_state)


def compute_baseline_stats(x_train: pd.DataFrame, bins: int = 10) -> dict[str, Any]:
    """Compute reference feature quantile edges and proportions strictly from training split."""
    stats: dict[str, Any] = {"n_reference": int(len(x_train)), "features": {}}
    for col in DRIFT_MONITORED_FEATURES:
        if col not in x_train.columns:
            continue
        series = pd.to_numeric(x_train[col], errors="coerce").dropna().to_numpy(dtype=float)
        if len(series) == 0:
            continue
        edges = np.unique(np.quantile(series, np.linspace(0.0, 1.0, bins + 1)))
        if len(edges) < 3:
            unique_vals, counts = np.unique(series, return_counts=True)
            stats["features"][col] = {
                "kind": "discrete",
                "values": unique_vals.tolist(),
                "proportions": (counts / counts.sum()).tolist(),
                "mean": float(np.mean(series)),
                "std": float(np.std(series)),
                "sample": series[:1000].tolist(),
            }
        else:
            edges[0] = -np.inf
            edges[-1] = np.inf
            counts, _ = np.histogram(series, bins=edges)
            props = np.clip(counts / max(counts.sum(), 1), 1e-6, None)
            props = props / props.sum()
            stats["features"][col] = {
                "kind": "continuous",
                "interior_edges": [float(e) for e in edges[1:-1]],
                "proportions": props.tolist(),
                "mean": float(np.mean(series)),
                "std": float(np.std(series)),
                "min": float(np.min(series)),
                "max": float(np.max(series)),
                "sample": series[:1000].tolist(),
            }
    return stats


def save_processed_artifacts(
    x_train: pd.DataFrame,
    x_test: pd.DataFrame,
    y_train: pd.Series,
    y_test: pd.Series,
    output_dir: Path | None = None,
) -> dict[str, Path]:
    """Persist train/test splits and reference baseline drift statistics."""
    settings = get_settings()
    target_dir = output_dir or settings.data_processed_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    train_df = x_train.copy()
    train_df["is_fraud"] = y_train.values
    test_df = x_test.copy()
    test_df["is_fraud"] = y_test.values

    train_path = target_dir / "train.csv"
    test_path = target_dir / "test.csv"
    baseline_path = target_dir / "baseline_stats.json"

    train_df.to_csv(train_path, index=False)
    test_df.to_csv(test_path, index=False)
    baseline_path.write_text(json.dumps(compute_baseline_stats(x_train), indent=2), encoding="utf-8")

    return {"train": train_path, "test": test_path, "baseline": baseline_path}
