"""Chronological delivery-risk experiment with checkout-time features only."""

import json
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (
    average_precision_score,
    roc_auc_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)
from src.config import PROCESSED, REPORTS, MODELS, ensure_directories

NUMERIC_FEATURES = [
    "merchandise_value",
    "freight_value",
    "item_count",
    "seller_count",
    "mean_product_weight_g",
    "promised_days",
    "purchase_weekday",
    "purchase_hour",
    "purchase_month_number",
]
CATEGORICAL_FEATURES = ["customer_state", "primary_seller_state", "primary_category"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def make_preprocessor():
    # Fill missing numbers with the training median, then put them on a similar scale.
    numeric = Pipeline(
        [("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]
    )
    # Categories become 0/1 columns. New categories at prediction time are ignored.
    categorical = Pipeline(
        [
            ("impute", SimpleImputer(strategy="most_frequent")),
            ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        [
            ("numeric", numeric, NUMERIC_FEATURES),
            ("categorical", categorical, CATEGORICAL_FEATURES),
        ]
    )


def evaluate(actual_labels, scores, threshold):
    # A score at or above the threshold becomes a late-delivery prediction.
    predicted = (scores >= threshold).astype(int)
    return {
        "rows": len(actual_labels),
        "late_rate": float(np.mean(actual_labels)),
        "average_precision": float(average_precision_score(actual_labels, scores)),
        "roc_auc": float(roc_auc_score(actual_labels, scores)),
        "precision": float(precision_score(actual_labels, predicted, zero_division=0)),
        "recall": float(recall_score(actual_labels, predicted, zero_division=0)),
        "f1": float(f1_score(actual_labels, predicted, zero_division=0)),
        "confusion_matrix": confusion_matrix(
            actual_labels, predicted, labels=[0, 1]
        ).tolist(),
    }


def choose_threshold(actual_labels, risk_scores):
    """Try cutoffs on validation data and keep the one with the highest F1."""
    best_threshold = 0.02
    best_f1 = -1.0

    for threshold in np.linspace(0.02, 0.80, 79):
        predicted_labels = risk_scores >= threshold
        score = f1_score(actual_labels, predicted_labels, zero_division=0)
        if score > best_f1:
            best_f1 = score
            best_threshold = float(threshold)

    return best_threshold


def choose_model(experiments):
    """Compare validation results only; leave the test results out of this choice."""
    best_name = None
    best_average_precision = -1.0

    for name, result in experiments.items():
        if result["average_precision"] > best_average_precision:
            best_name = name
            best_average_precision = result["average_precision"]

    return best_name


def temporal_split(data):
    """Use older orders for training and newer orders for validation and testing."""
    ordered = data.sort_values(["order_purchase_timestamp", "order_id"]).copy()
    validation_start = ordered.iloc[int(len(ordered) * 0.70)].order_purchase_timestamp
    test_start = ordered.iloc[int(len(ordered) * 0.85)].order_purchase_timestamp
    # Historical labels must have become available before the next experiment window.
    purchase_date = ordered["order_purchase_timestamp"]
    delivery_date = ordered["order_delivered_customer_date"]

    train_mask = (purchase_date < validation_start) & (delivery_date < validation_start)
    validation_mask = (
        (purchase_date >= validation_start)
        & (purchase_date < test_start)
        & (delivery_date < test_start)
    )
    test_mask = purchase_date >= test_start

    train = ordered.loc[train_mask]
    validation = ordered.loc[validation_mask]
    test = ordered.loc[test_mask]
    for name, frame in [("train", train), ("validation", validation), ("test", test)]:
        if frame.empty or frame.is_late.nunique() != 2:
            raise ValueError(f"{name} needs both late and on-time examples")
    return train, validation, test, validation_start, test_start


def main():
    ensure_directories()
    data = pd.read_csv(
        PROCESSED / "order_mart.csv",
        parse_dates=["order_purchase_timestamp", "order_delivered_customer_date"],
    )
    valid = (
        data.order_status.eq("delivered")
        & data.is_late.notna()
        & data.delivery_days.ge(0)
        & data.promised_days.ge(0)
        & data.item_count.notna()
        & data.order_purchase_timestamp.notna()
    )
    eligible = data.loc[valid].copy()
    train, validation, test, validation_start, test_start = temporal_split(eligible)
    candidates = {
        "logistic_regression": LogisticRegression(
            max_iter=1500, class_weight="balanced", random_state=42
        ),
        "gradient_boosting": HistGradientBoostingClassifier(
            max_iter=150,
            max_leaf_nodes=15,
            learning_rate=0.08,
            l2_regularization=2,
            early_stopping=False,
            random_state=42,
        ),
    }
    experiments = {}
    fitted_models = {}
    for name, estimator in candidates.items():
        model = Pipeline([("prepare", make_preprocessor()), ("model", estimator)])
        model.fit(train[FEATURES], train.is_late.astype(int))
        scores = model.predict_proba(validation[FEATURES])[:, 1]
        threshold = choose_threshold(validation["is_late"], scores)
        experiments[name] = {
            "threshold": threshold,
            **evaluate(validation.is_late.astype(int), scores, threshold),
        }
        fitted_models[name] = model
    winner = choose_model(experiments)
    model = fitted_models[winner]
    threshold = experiments[winner]["threshold"]
    # The holdout is evaluated only after candidate and threshold selection.
    test_scores = model.predict_proba(test[FEATURES])[:, 1]
    baseline = DummyClassifier(strategy="prior").fit(
        np.zeros((len(train), 1)), train.is_late.astype(int)
    )
    baseline_scores = baseline.predict_proba(np.zeros((len(test), 1)))[:, 1]
    metrics = {
        "selected_model": winner,
        "threshold": threshold,
        "features": FEATURES,
        "prediction_time": "Checkout, assuming item, seller, freight, and promised-date data are available",
        "eligible_orders": len(eligible),
        "excluded_orders": int((~valid).sum()),
        "validation_start": str(validation_start),
        "test_start": str(test_start),
        "split_rows": {
            "train": len(train),
            "validation": len(validation),
            "test": len(test),
        },
        "excluded_for_label_availability": len(eligible)
        - len(train)
        - len(validation)
        - len(test),
        "validation_experiments": experiments,
        "test": evaluate(test.is_late.astype(int), test_scores, threshold),
        "baseline_test": evaluate(test.is_late.astype(int), baseline_scores, 0.5),
        "limitations": [
            "Historical Brazilian marketplace data from 2016–2018; no evidence of current-world performance.",
            "Only delivered orders with known, valid dates are modeled. Canceled and unresolved orders are excluded.",
            "Risk scores are not externally calibrated probabilities.",
            "Training and validation exclude deliveries not yet observed at the next cutoff; this can favor shorter deliveries.",
            "End-of-dataset incomplete outcomes can bias the holdout.",
            "No live integration or measured business impact; monitor and validate before operational use.",
        ],
    }
    (REPORTS / "model_metrics.json").write_text(json.dumps(metrics, indent=2))
    joblib.dump(
        {
            "model": model,
            "features": FEATURES,
            "threshold": threshold,
            "model_name": winner,
        },
        MODELS / "delivery_risk.joblib",
    )
    predictions = test[
        ["order_id", "order_purchase_timestamp", "is_late", "customer_state"]
    ].copy()
    predictions["risk_score"] = test_scores
    predictions["predicted_late"] = (test_scores >= threshold).astype(int)
    predictions.to_csv(PROCESSED / "holdout_predictions.csv", index=False)
    print(
        json.dumps(
            {
                "selected_model": winner,
                "threshold": threshold,
                "test": metrics["test"],
                "baseline": metrics["baseline_test"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
