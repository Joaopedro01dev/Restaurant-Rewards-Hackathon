"""
Evaluate the trained reward recommender on the mentor-provided test answer key.

Usage from backend root:
    python scripts/evaluate_model_on_test_answer_key.py \
        --orders orders_test.csv \
        --answers reward_targets_test_answer_key.csv \
        --model ml/reward_recommender_bundle.pkl

Output:
    test_answer_predictions.csv

This script does NOT populate the database. It is only for validating whether the
model predicts the hidden test labels well.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, f1_score


def _mode_or_unknown(series: pd.Series) -> str:
    mode_values = series.mode(dropna=True)
    if len(mode_values) == 0:
        return "unknown"
    return str(mode_values.iloc[0])


def build_customer_features(orders_df: pd.DataFrame) -> pd.DataFrame:
    """Same customer-level feature engineering used in the Colab training code."""

    orders = orders_df.copy()
    orders.columns = orders.columns.str.strip().str.lower()

    orders = orders.drop_duplicates(subset=["order_id"])
    orders["order_datetime"] = pd.to_datetime(orders["order_datetime"], errors="coerce")

    numeric_cols = [
        "dish_price",
        "delivery_fee",
        "coupon_discount_value",
        "points_earned",
        "points_balance_after_order",
        "order_rating",
    ]
    for col in numeric_cols:
        orders[col] = pd.to_numeric(orders[col], errors="coerce")

    bool_map = {
        True: 1,
        False: 0,
        "True": 1,
        "False": 0,
        "true": 1,
        "false": 0,
        "yes": 1,
        "no": 0,
        "sim": 1,
        "não": 0,
        "nao": 0,
        1: 1,
        0: 0,
    }
    orders["used_coupon"] = orders["used_coupon"].map(bool_map).fillna(0).astype(int)

    orders["dish_price"] = orders["dish_price"].fillna(orders["dish_price"].median())
    orders["delivery_fee"] = orders["delivery_fee"].fillna(0)
    orders["coupon_discount_value"] = orders["coupon_discount_value"].fillna(0)
    orders["points_earned"] = orders["points_earned"].fillna(0)
    orders["points_balance_after_order"] = orders["points_balance_after_order"].fillna(0)
    orders["order_rating"] = orders["order_rating"].fillna(orders["order_rating"].median())

    for col in ["dish_category", "order_period"]:
        orders[col] = orders[col].fillna("unknown")

    orders["order_total_estimated"] = (
        orders["dish_price"] + orders["delivery_fee"] - orders["coupon_discount_value"]
    ).clip(lower=0)

    orders = orders.sort_values(["customer_id", "order_datetime"])
    snapshot_date = orders["order_datetime"].max() + pd.Timedelta(days=1)

    customer_base = orders.groupby("customer_id").agg(
        total_orders=("order_id", "nunique"),
        first_order_datetime=("order_datetime", "min"),
        last_order_datetime=("order_datetime", "max"),
        total_spent=("order_total_estimated", "sum"),
        avg_order_value=("order_total_estimated", "mean"),
        avg_dish_price=("dish_price", "mean"),
        avg_delivery_fee=("delivery_fee", "mean"),
        max_delivery_fee=("delivery_fee", "max"),
        coupon_usage_rate=("used_coupon", "mean"),
        avg_coupon_discount=("coupon_discount_value", "mean"),
        total_coupon_discount=("coupon_discount_value", "sum"),
        avg_points_earned=("points_earned", "mean"),
        total_points_earned=("points_earned", "sum"),
        latest_points_balance=("points_balance_after_order", "last"),
        avg_rating=("order_rating", "mean"),
        low_rating_count=("order_rating", lambda x: int((x <= 3).sum())),
        high_rating_rate=("order_rating", lambda x: float((x >= 4).mean())),
        favorite_category=("dish_category", _mode_or_unknown),
        favorite_order_period=("order_period", _mode_or_unknown),
    ).reset_index()

    customer_base["customer_lifetime_days"] = (
        customer_base["last_order_datetime"] - customer_base["first_order_datetime"]
    ).dt.days.clip(lower=1)

    customer_base["days_since_last_order"] = (
        snapshot_date - customer_base["last_order_datetime"]
    ).dt.days

    customer_base["orders_per_month"] = (
        customer_base["total_orders"] / (customer_base["customer_lifetime_days"] / 30)
    )

    category_share = pd.crosstab(
        orders["customer_id"], orders["dish_category"], normalize="index"
    ).add_prefix("share_category_").reset_index()

    period_share = pd.crosstab(
        orders["customer_id"], orders["order_period"], normalize="index"
    ).add_prefix("share_period_").reset_index()

    customer_features = (
        customer_base
        .merge(category_share, on="customer_id", how="left")
        .merge(period_share, on="customer_id", how="left")
        .fillna(0)
    )

    return customer_features


def _model_classes(model: Any) -> np.ndarray:
    if hasattr(model, "classes_"):
        return model.classes_
    if hasattr(model, "named_steps") and "model" in model.named_steps:
        return model.named_steps["model"].classes_
    raise RuntimeError("Could not read classes from model.")


def top_k_accuracy(probabilities: np.ndarray, classes: np.ndarray, y_true: pd.Series, k: int = 3) -> float:
    correct = 0
    y_true_values = list(y_true)
    for i, true_label in enumerate(y_true_values):
        top_indices = np.argsort(probabilities[i])[::-1][:k]
        top_classes = set(classes[top_indices])
        if true_label in top_classes:
            correct += 1
    return correct / len(y_true_values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--orders", default="orders_test.csv")
    parser.add_argument("--answers", default="reward_targets_test_answer_key.csv")
    parser.add_argument("--model", default="ml/reward_recommender_bundle.pkl")
    parser.add_argument("--output", default="test_answer_predictions.csv")
    args = parser.parse_args()

    orders_path = Path(args.orders)
    answers_path = Path(args.answers)
    model_path = Path(args.model)

    if not orders_path.exists():
        raise FileNotFoundError(f"Orders CSV not found: {orders_path}")
    if not answers_path.exists():
        raise FileNotFoundError(f"Answer key CSV not found: {answers_path}")
    if not model_path.exists():
        raise FileNotFoundError(f"Model bundle not found: {model_path}")

    orders = pd.read_csv(orders_path)
    answers = pd.read_csv(answers_path)
    answers.columns = answers.columns.str.strip().str.lower()

    features = build_customer_features(orders)
    dataset = features.merge(answers, on="customer_id", how="inner")

    if dataset.empty:
        raise RuntimeError("No customer_id overlap between orders and answer key.")

    loaded = joblib.load(model_path)
    if isinstance(loaded, dict):
        model = loaded["model"]
        feature_columns = loaded.get("feature_columns")
    else:
        model = loaded
        feature_columns = None

    X = dataset.drop(
        columns=[
            "customer_id",
            "next_reward_redeemed",
            "first_order_datetime",
            "last_order_datetime",
        ],
        errors="ignore",
    )

    if feature_columns:
        X = X.reindex(columns=feature_columns, fill_value=0)

    y_true = dataset["next_reward_redeemed"]
    y_pred = model.predict(X)
    probabilities = model.predict_proba(X)
    classes = _model_classes(model)

    print(f"Customers evaluated: {len(dataset)}")
    print(f"Accuracy: {accuracy_score(y_true, y_pred):.4f}")
    print(f"Macro F1: {f1_score(y_true, y_pred, average='macro'):.4f}")
    print(f"Top-3 accuracy: {top_k_accuracy(probabilities, classes, y_true, k=3):.4f}")
    print("\nClassification report:")
    print(classification_report(y_true, y_pred))

    results = dataset[["customer_id", "next_reward_redeemed"]].copy()
    results["predicted_reward"] = y_pred

    for rank in range(1, 4):
        top_indices = np.argsort(probabilities, axis=1)[:, ::-1][:, rank - 1]
        results[f"top_{rank}_reward"] = classes[top_indices]
        results[f"top_{rank}_probability"] = probabilities[np.arange(len(probabilities)), top_indices].round(4)

    for i, reward_class in enumerate(classes):
        results[f"prob_{reward_class}"] = probabilities[:, i].round(4)

    output_path = Path(args.output)
    results.to_csv(output_path, index=False)
    print(f"\nSaved predictions to: {output_path}")


if __name__ == "__main__":
    main()
