"""Export a small synthetic-data model for the browser-only portfolio."""

from __future__ import annotations

import json
from pathlib import Path

from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from app.ml.data_pipeline import generate_synthetic_transactions

FEATURES = {
    "amount": "Transaction amount",
    "country_mismatch": "Country mismatch",
    "card_present": "Card present",
    "tx_count_1h": "Transactions in the past hour",
    "tx_count_24h": "Transactions in the past day",
    "distance_from_home_km": "Distance from home",
    "account_age_days": "Account age",
}


def export(output_path: Path) -> None:
    data = generate_synthetic_transactions(n_samples=6000, seed=42)
    training, _ = train_test_split(data, stratify=data["is_fraud"], random_state=42)
    scaler = StandardScaler()
    model = LogisticRegression(class_weight="balanced", random_state=42)
    model.fit(scaler.fit_transform(training[list(FEATURES)]), training["is_fraud"])
    artifact = {
        "intercept": float(model.intercept_[0]),
        "features": [
            {"key": key, "label": label, "mean": float(mean), "scale": float(scale), "weight": float(weight)}
            for (key, label), mean, scale, weight in zip(
                FEATURES.items(), scaler.mean_, scaler.scale_, model.coef_[0], strict=True
            )
        ],
    }
    output_path.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    export(Path(__file__).resolve().parents[3] / "frontend/src/services/portfolio-model.json")
