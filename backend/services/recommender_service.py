from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from flask import current_app
from sqlalchemy import select

from factory import db
from models import Coupons, Dishe, Dish_Categories, Order, User
from models.reward_redemption import RewardRedemption
from services.loyalty_service import calculate_coupon_discount_value


class RecommendationError(Exception):
    """Base exception for expected recommendation errors."""


class ModelNotFoundError(RecommendationError):
    """Raised when reward_recommender_bundle.pkl is missing."""


class UserHasNoOrdersError(RecommendationError):
    """Raised when the user has no order history to build features from."""


REWARD_LABELS = [
    "discount_5_percent",
    "discount_10_percent",
    "discount_25_percent",
    "free_delivery",
    "free_drink",
    "free_dessert",
    "free_side_dish",
    "combo_upgrade",
]


def _model_path() -> Path:
    return Path(current_app.root_path) / "ml" / "reward_recommender_bundle.pkl"


@lru_cache(maxsize=1)
def load_model_bundle() -> dict[str, Any]:
    """
    Loads the trained model exported from Colab.

    Expected format:
    bundle = {
        "model": pipeline,
        "feature_columns": X.columns.tolist()
    }
    """

    path = _model_path()
    if not path.exists():
        raise ModelNotFoundError(
            f"Model file not found at {path}. Export reward_recommender_bundle.pkl "
            "from Colab and place it inside backend/ml/."
        )

    loaded = joblib.load(path)

    # Support both the recommended dict bundle and the older raw pipeline file.
    if isinstance(loaded, dict):
        return loaded

    return {"model": loaded, "feature_columns": None}


def _mode_or_unknown(values: pd.Series) -> str:
    mode_values = values.mode(dropna=True)
    if len(mode_values) == 0:
        return "unknown"
    return str(mode_values.iloc[0])


def _get_order_rows_for_user(user: User) -> pd.DataFrame:
    """
    Converts this backend's Order rows into the same order-like columns used
    during the Colab feature engineering step.
    """

    orders = db.session.scalars(
        select(Order)
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.asc(), Order.id.asc())
    ).all()

    if not orders:
        raise UserHasNoOrdersError("User has no orders yet.")

    dish_ids = {order.dishe_id for order in orders}
    coupon_ids = {order.coupon_id for order in orders if order.coupon_id is not None}

    dishes = db.session.scalars(select(Dishe).where(Dishe.id.in_(dish_ids))).all()
    dish_map = {dish.id: dish for dish in dishes}

    category_ids = {dish.category_id for dish in dishes if dish.category_id is not None}
    categories = db.session.scalars(
        select(Dish_Categories).where(Dish_Categories.id.in_(category_ids))
    ).all()
    category_map = {category.id: category.name for category in categories}

    coupon_map: dict[int, Coupons] = {}
    if coupon_ids:
        coupons = db.session.scalars(select(Coupons).where(Coupons.id.in_(coupon_ids))).all()
        coupon_map = {coupon.id: coupon for coupon in coupons}

    rows = []
    for order in orders:
        dish = dish_map.get(order.dishe_id)
        coupon = coupon_map.get(order.coupon_id) if order.coupon_id else None

        unit_price = float(getattr(order, "dish_price", None) or (dish.price if dish else 0.0))
        quantity = int(order.quantity or 1)
        subtotal = unit_price * quantity
        delivery_fee = float(order.delivery or 0.0)

        saved_discount = getattr(order, "coupon_discount_value", None)
        if saved_discount is None:
            coupon_discount = calculate_coupon_discount_value(subtotal, delivery_fee, coupon)
        else:
            coupon_discount = float(saved_discount or 0.0)

        order_total = max(subtotal + delivery_fee - coupon_discount, 0.0)

        saved_points_earned = getattr(order, "points_earned", None)
        points_earned = int(saved_points_earned if saved_points_earned is not None else order_total)

        saved_points_balance = getattr(order, "points_balance_after_order", None)
        points_balance_after_order = int(
            saved_points_balance if saved_points_balance is not None else (user.points or 0)
        )

        saved_rating = getattr(order, "order_rating", None)
        order_rating = float(saved_rating if saved_rating is not None else 4.0)

        dish_category = "unknown"
        if dish is not None and dish.category_id is not None:
            dish_category = category_map.get(dish.category_id, "unknown")

        rows.append(
            {
                "order_id": order.id,
                "customer_id": user.id,
                "order_datetime": order.created_at,
                "dish_name": dish.name if dish else "unknown",
                "dish_category": dish_category,
                "dish_price": unit_price,
                "delivery_fee": delivery_fee,
                "used_coupon": 1 if bool(order.coupon_id or order.used_coupom) else 0,
                "coupon_discount_value": coupon_discount,
                "payment_method": order.payment_method or "unknown",
                "order_period": order.period or "unknown",
                "points_earned": points_earned,
                "points_balance_after_order": points_balance_after_order,
                "order_rating": order_rating,
                "customer_first_name": user.name or "unknown",
                "app_version": "backend",
                "order_total_estimated": order_total,
            }
        )

    return pd.DataFrame(rows)


def build_customer_features_for_user(user: User) -> pd.DataFrame:
    """
    Builds one customer-level row, matching the Colab feature engineering.
    """

    orders = _get_order_rows_for_user(user)

    orders["order_datetime"] = pd.to_datetime(orders["order_datetime"], errors="coerce")
    orders = orders.sort_values(["customer_id", "order_datetime"])

    # Use current date in production so recency is meaningful.
    snapshot_date = pd.Timestamp.utcnow().tz_localize(None)
    orders["order_datetime"] = orders["order_datetime"].dt.tz_localize(None)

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
    ).dt.days.clip(lower=0)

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


def _expected_input_columns(model: Any, feature_columns: list[str] | None) -> list[str] | None:
    """
    Returns the raw input columns expected by the trained sklearn pipeline.

    Why this exists:
    - In Colab, the model was trained with columns like share_category_dessert
      and share_category_drink.
    - In production, /recommendations/me builds features for ONE customer at a
      time. If that customer never ordered dessert, pandas.crosstab will not
      create share_category_dessert.
    - sklearn's ColumnTransformer requires every column seen during training to
      exist at prediction time, even if the value should simply be 0.

    So we use the fitted pipeline/preprocessor metadata as the source of truth,
    and only fall back to the saved feature_columns from the joblib bundle
    when that metadata is not available.
    """

    # Most likely case: Pipeline([("preprocessor", ColumnTransformer(...)), ...])
    # Prefer the fitted preprocessor metadata because it is the source of truth
    # for what sklearn will require at predict_proba time.
    preprocessor = None
    if hasattr(model, "named_steps"):
        preprocessor = model.named_steps.get("preprocessor")

    if preprocessor is not None:
        names = getattr(preprocessor, "feature_names_in_", None)
        if names is not None:
            return list(names)

        columns: list[str] = []
        transformers = getattr(preprocessor, "transformers_", None) or getattr(
            preprocessor, "transformers", []
        )
        for _, _, cols in transformers:
            if cols is None or cols == "drop":
                continue
            if isinstance(cols, slice):
                continue
            if isinstance(cols, str):
                columns.append(cols)
            else:
                try:
                    columns.extend(list(cols))
                except TypeError:
                    pass

        if columns:
            # Preserve order and remove duplicates.
            return list(dict.fromkeys(columns))

    names = getattr(model, "feature_names_in_", None)
    if names is not None:
        return list(names)

    if feature_columns:
        return list(feature_columns)

    return None


def _prepare_model_input(
    features: pd.DataFrame,
    feature_columns: list[str] | None,
    model: Any | None = None,
) -> pd.DataFrame:
    model_input = features.drop(
        columns=["customer_id", "first_order_datetime", "last_order_datetime"],
        errors="ignore",
    )

    expected_columns = _expected_input_columns(model, feature_columns) if model is not None else feature_columns

    if expected_columns:
        # Missing training-time columns become 0. Extra production-only columns are dropped.
        # This is the important fix for errors like:
        # ValueError: columns are missing: {'share_category_dessert', 'share_category_drink'}
        model_input = model_input.reindex(columns=expected_columns, fill_value=0)

    return model_input


def _model_classes(model: Any) -> np.ndarray:
    if hasattr(model, "classes_"):
        return model.classes_

    if hasattr(model, "named_steps") and "model" in model.named_steps:
        return model.named_steps["model"].classes_

    raise RecommendationError("Could not read reward classes from the trained model.")


def _coupon_reward_type(coupon: Coupons) -> str:
    return (getattr(coupon, "reward_type", None) or coupon.code).strip().lower()


def _coupon_is_active(coupon: Coupons) -> bool:
    return bool(getattr(coupon, "is_active", True))


def _get_reward_catalog() -> dict[str, Coupons]:
    coupons = db.session.scalars(select(Coupons).order_by(Coupons.id)).all()
    catalog = {}
    for coupon in coupons:
        if _coupon_is_active(coupon):
            catalog[_coupon_reward_type(coupon)] = coupon
    return catalog


def _get_active_coupon_ids(user_id: int) -> set[int]:
    active_redemptions = db.session.scalars(
        select(RewardRedemption)
        .where(RewardRedemption.user_id == user_id)
        .where(RewardRedemption.status == RewardRedemption.STATUS_ACTIVE)
    ).all()
    return {redemption.coupon_id for redemption in active_redemptions}


def _rank_rewards(user: User, probabilities: np.ndarray, classes: np.ndarray) -> list[dict[str, Any]]:
    reward_catalog = _get_reward_catalog()
    active_coupon_ids = _get_active_coupon_ids(user.id)
    user_points = int(user.points or 0)

    ranked_indices = np.argsort(probabilities)[::-1]
    ranked_rewards = []

    for idx in ranked_indices:
        reward_type = str(classes[idx])
        probability = float(probabilities[idx])
        coupon = reward_catalog.get(reward_type)

        if coupon is None:
            ranked_rewards.append(
                {
                    "reward_type": reward_type,
                    "coupon_id": None,
                    "title": reward_type.replace("_", " ").title(),
                    "probability": round(probability, 4),
                    "points_required": None,
                    "status": "unavailable_in_catalog",
                }
            )
            continue

        points_required = int(coupon.points_required or 0)

        if coupon.id in active_coupon_ids:
            status = "already_active"
        elif user_points < points_required:
            status = "locked_not_enough_points"
        else:
            status = "available"

        ranked_rewards.append(
            {
                "reward_type": reward_type,
                "coupon_id": coupon.id,
                "title": coupon.title,
                "probability": round(probability, 4),
                "points_required": points_required,
                "status": status,
            }
        )

    return ranked_rewards


def _generate_explanation(features: pd.DataFrame, best_reward: dict[str, Any] | None) -> list[str]:
    row = features.iloc[0]
    explanations: list[str] = []

    reward_type = best_reward["reward_type"] if best_reward else None

    if float(row.get("avg_delivery_fee", 0)) >= 5:
        explanations.append("Customer usually pays a relevant delivery fee.")

    if float(row.get("coupon_usage_rate", 0)) >= 0.5:
        explanations.append("Customer often uses coupons or rewards.")
    elif float(row.get("coupon_usage_rate", 0)) > 0:
        explanations.append("Customer has used coupons before.")

    favorite_category = str(row.get("favorite_category", "unknown"))
    if favorite_category and favorite_category != "unknown":
        explanations.append(f"Customer frequently orders from the {favorite_category} category.")

    favorite_period = str(row.get("favorite_order_period", "unknown"))
    if favorite_period and favorite_period != "unknown":
        explanations.append(f"Customer usually orders during {favorite_period}.")

    if int(row.get("days_since_last_order", 0)) >= 30:
        explanations.append("Customer has not ordered recently, so a reward can help reactivate them.")

    if reward_type == "free_delivery":
        explanations.append("Free delivery can reduce friction for the next order.")
    elif reward_type and reward_type.startswith("discount_"):
        explanations.append("A discount is a good fit for a price-sensitive customer.")
    elif reward_type == "combo_upgrade":
        explanations.append("A combo upgrade can increase perceived value without only reducing price.")

    if not explanations:
        explanations.append("Recommendation is based on similar customers' historical reward redemptions.")

    return explanations[:5]


def get_recommendations_for_user(user: User, top_k: int | None = None) -> dict[str, Any]:
    """
    Main function used by GET /recommendations/me.
    """

    bundle = load_model_bundle()
    model = bundle["model"]
    feature_columns = bundle.get("feature_columns")

    features = build_customer_features_for_user(user)
    model_input = _prepare_model_input(features, feature_columns, model)

    probabilities = model.predict_proba(model_input)[0]
    classes = _model_classes(model)

    ranked_rewards = _rank_rewards(user, probabilities, classes)
    if top_k is not None:
        ranked_rewards = ranked_rewards[:top_k]

    best_available_reward = next(
        (reward for reward in ranked_rewards if reward["status"] == "available"),
        None,
    )

    explanation = _generate_explanation(features, best_available_reward or ranked_rewards[0])

    return {
        "customer_id": user.id,
        "points": int(user.points or 0),
        "best_available_reward": best_available_reward,
        "ranked_rewards": ranked_rewards,
        "explanation": explanation,
    }
