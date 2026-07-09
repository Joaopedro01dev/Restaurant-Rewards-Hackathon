from datetime import datetime, timezone

from factory import db
from sqlalchemy import select

from models import Coupons, User
from models.reward_redemption import RewardRedemption


class LoyaltyError(Exception):
    """Base exception for expected loyalty flow errors."""


class NotEnoughPointsError(LoyaltyError):
    """Raised when a user tries to redeem a reward without enough points."""


class AlreadyRedeemedError(LoyaltyError):
    """Raised when a user already has the same reward active."""


def calculate_points_earned(
    dish_price: float,
    delivery_fee: float = 0.0,
    coupon_discount_value: float = 0.0,
    dish_category: str | None = None,
) -> int:
    """
    Calculates points using the same rule as the dataset.

    Dataset rule:
        net_value = max(1.0, dish_price + delivery_fee - coupon_discount_value)
        points_earned = max(1, round(net_value * 1.25)) if dish_category == "combo" else max(1, round(net_value))

    In the backend, `dish_price` can be the order subtotal when quantity > 1.
    That means the formula still works for multi-item orders.
    """

    net_value = max(
        1.0,
        float(dish_price or 0.0)
        + float(delivery_fee or 0.0)
        - float(coupon_discount_value or 0.0),
    )

    normalized_category = (dish_category or "").strip().lower()
    multiplier = 1.25 if normalized_category == "combo" else 1.0

    return max(1, round(net_value * multiplier))


def _coupon_reward_type(coupon: Coupons) -> str:
    """
    Prefer the new coupons.reward_type field.
    Fallback to code so the function still works during migration.
    """

    return getattr(coupon, "reward_type", None) or coupon.code


def _parse_discount_percent(reward_type: str, coupon_value: float) -> float:
    """
    Converts reward labels like discount_10_percent to 0.10.
    If parsing fails, use coupon.value as percentage.
    """

    if reward_type.startswith("discount_") and reward_type.endswith("_percent"):
        middle = reward_type.removeprefix("discount_").removesuffix("_percent")
        try:
            return float(middle) / 100
        except ValueError:
            pass

    # Supports coupons with value=10 meaning 10%, or value=0.10 meaning 10%.
    if coupon_value > 1:
        return coupon_value / 100

    return coupon_value


def calculate_coupon_discount_value(
    subtotal: float,
    delivery_fee: float,
    coupon: Coupons | None,
) -> float:
    """
    Calculates how much money the reward removes from the order.

    Supported reward_type examples:
    - discount_5_percent
    - discount_10_percent
    - discount_25_percent
    - free_delivery
    - free_drink/free_dessert/free_side_dish/combo_upgrade as fixed value coupons
    """

    if coupon is None:
        return 0.0

    subtotal = max(float(subtotal), 0.0)
    delivery_fee = max(float(delivery_fee), 0.0)
    coupon_value = max(float(coupon.value or 0.0), 0.0)
    reward_type = _coupon_reward_type(coupon).strip().lower()

    if reward_type == "free_delivery":
        return round(delivery_fee, 2)

    if reward_type.startswith("discount_"):
        discount_percent = _parse_discount_percent(reward_type, coupon_value)
        return round(min(subtotal * discount_percent, subtotal), 2)

    # For free_drink, free_dessert, combo_upgrade, etc.
    # The backend currently does not know item add-ons, so coupon.value is used
    # as a fixed discount amount and capped by the subtotal.
    return round(min(coupon_value, subtotal), 2)


def calculate_order_total(subtotal: float, delivery_fee: float, discount_value: float) -> float:
    return round(max(float(subtotal) + float(delivery_fee) - float(discount_value), 0.0), 2)


def get_active_redemptions(user_id: int) -> list[RewardRedemption]:
    return db.session.scalars(
        select(RewardRedemption)
        .where(RewardRedemption.user_id == user_id)
        .where(RewardRedemption.status == RewardRedemption.STATUS_ACTIVE)
        .order_by(RewardRedemption.created_at.desc())
    ).all()


def user_has_active_coupon(user_id: int, coupon_id: int) -> bool:
    return (
        db.session.scalars(
            select(RewardRedemption)
            .where(RewardRedemption.user_id == user_id)
            .where(RewardRedemption.coupon_id == coupon_id)
            .where(RewardRedemption.status == RewardRedemption.STATUS_ACTIVE)
        ).first()
        is not None
    )


def redeem_reward(user: User, coupon: Coupons) -> RewardRedemption:
    """
    Redeems a coupon/reward by spending user points.
    This function mutates the user and creates RewardRedemption, but does not
    commit; the controller should commit the transaction.
    """

    user_points = int(user.points or 0)
    points_required = int(coupon.points_required or 0)

    if user_points < points_required:
        raise NotEnoughPointsError("User does not have enough points for this reward.")

    if user_has_active_coupon(user.id, coupon.id):
        raise AlreadyRedeemedError("User already has this reward active.")

    redemption = RewardRedemption(
        user_id=user.id,
        coupon_id=coupon.id,
        points_spent=points_required,
        status=RewardRedemption.STATUS_ACTIVE,
    )

    user.points = user_points - points_required
    db.session.add(redemption)

    return redemption


def mark_redemption_used(redemption: RewardRedemption):
    """Marks an active redeemed reward as used in an order."""

    redemption.status = RewardRedemption.STATUS_USED
    redemption.used_at = datetime.now(timezone.utc)


def apply_points_after_order(
    user: User,
    dish_price: float,
    delivery_fee: float = 0.0,
    coupon_discount_value: float = 0.0,
    dish_category: str | None = None,
) -> int:
    """
    Adds points earned from an order to the user's balance.

    Uses the dataset formula implemented in calculate_points_earned().
    Returns the amount of points earned.
    """

    points_earned = calculate_points_earned(
        dish_price=dish_price,
        delivery_fee=delivery_fee,
        coupon_discount_value=coupon_discount_value,
        dish_category=dish_category,
    )
    user.points = int(user.points or 0) + points_earned
    return points_earned
