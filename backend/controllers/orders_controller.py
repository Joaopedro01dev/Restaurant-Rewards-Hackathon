from datetime import datetime
from typing import List

from factory import api, db
from flask import Blueprint, request
from flask_jwt_extended import current_user, jwt_required
from pydantic import BaseModel
from sqlalchemy import select
from spectree import Response

from models import Coupons, Dishe, Dish_Categories, Order, OrderHistory, RewardRedemption
from services.loyalty_service import (
    apply_points_after_order,
    calculate_coupon_discount_value,
    calculate_order_total,
    mark_redemption_used,
)
from utils.response_schema import GenericResponse

orders_controller = Blueprint("orders_controller", __name__, url_prefix="/orders")


class OrderMessage(BaseModel):
    dishe_id: int
    quantity: int = 1
    payment_method: str = "cash"
    period: str = "morning"
    delivery: float = 0.0

    # Preferred way: user first redeems a coupon, then uses this redemption in an order.
    reward_redemption_id: int | None = None

    # Backward-compatible option. If sent, the backend looks for an active
    # redemption for this coupon owned by the current user.
    coupon_id: int | None = None

    # Optional rating. You may also create a separate route later to rate an order.
    order_rating: float | None = None


class OrderResponse(BaseModel):
    id: int
    user_id: int
    dishe_id: int
    dish_name: str
    quantity: int
    payment_method: str
    period: str
    delivery: float
    coupon_id: int | None
    reward_redemption_id: int | None
    used_coupom: bool
    dish_price: float
    subtotal: float
    coupon_discount_value: float
    final_total: float
    points_earned: int
    points_balance_after_order: int
    order_rating: float | None = None
    created_at: datetime


def _order_to_response(order: Order, dish_name: str) -> dict:
    return {
        "id": order.id,
        "user_id": order.user_id,
        "dishe_id": order.dishe_id,
        "dish_name": dish_name,
        "quantity": order.quantity,
        "payment_method": order.payment_method,
        "period": order.period,
        "delivery": float(order.delivery or 0.0),
        "coupon_id": order.coupon_id,
        "reward_redemption_id": order.reward_redemption_id,
        "used_coupom": order.used_coupom,
        "dish_price": float(order.dish_price or 0.0),
        "subtotal": order.subtotal,
        "coupon_discount_value": float(order.coupon_discount_value or 0.0),
        "final_total": order.final_total,
        "points_earned": int(order.points_earned or 0),
        "points_balance_after_order": int(order.points_balance_after_order or 0),
        "order_rating": order.order_rating,
        "created_at": order.created_at,
    }


def _require_admin():
    if not current_user.is_admin:
        return {"msg": "Admin permission is required."}, 403

    return None


def _require_user():
    if current_user.role != current_user.ROLE_USER:
        return {"msg": "User permission is required."}, 403

    return None


def _get_dish_name_map(dishe_ids: set[int]) -> dict[int, str]:
    if not dishe_ids:
        return {}

    dishes = db.session.scalars(select(Dishe).where(Dishe.id.in_(dishe_ids))).all()

    return {dish.id: dish.name for dish in dishes}


def _get_dish_category_name(dish: Dishe) -> str:
    if dish.category_id is None:
        return "unknown"

    category = db.session.get(Dish_Categories, dish.category_id)
    if category is None:
        return "unknown"

    return category.name


def _list_orders_response(orders: list[Order]) -> list[dict]:
    dish_name_map = _get_dish_name_map({order.dishe_id for order in orders})

    return [
        _order_to_response(order, dish_name_map.get(order.dishe_id, ""))
        for order in orders
    ]


def _find_active_redemption_by_coupon_id(coupon_id: int) -> RewardRedemption | None:
    return db.session.scalars(
        select(RewardRedemption)
        .where(RewardRedemption.user_id == current_user.id)
        .where(RewardRedemption.coupon_id == coupon_id)
        .where(RewardRedemption.status == RewardRedemption.STATUS_ACTIVE)
        .order_by(RewardRedemption.created_at.asc())
    ).first()


def _validate_reward_for_order(
    reward_redemption_id: int | None,
    coupon_id: int | None,
) -> tuple[Coupons | None, RewardRedemption | None, tuple[dict, int] | None]:
    """
    Validates the redeemed reward before it is used in an order.

    The customer cannot use a reward directly from the catalog. They must first
    redeem it using points, which creates RewardRedemption(status='active').
    """

    if reward_redemption_id is None and coupon_id is None:
        return None, None, None

    redemption = None

    if reward_redemption_id is not None:
        redemption = db.session.get(RewardRedemption, reward_redemption_id)
        if redemption is None:
            return None, None, ({"msg": "Reward redemption not found."}, 400)

        if redemption.user_id != current_user.id:
            return None, None, ({"msg": "Reward redemption does not belong to this user."}, 403)

        if coupon_id is not None and redemption.coupon_id != coupon_id:
            return None, None, ({"msg": "coupon_id does not match reward_redemption_id."}, 400)

    if redemption is None and coupon_id is not None:
        redemption = _find_active_redemption_by_coupon_id(coupon_id)
        if redemption is None:
            return None, None, ({"msg": "Redeem this coupon before using it in an order."}, 400)

    if redemption.status != RewardRedemption.STATUS_ACTIVE:
        return None, None, ({"msg": "Reward redemption is not active."}, 400)

    coupon = db.session.get(Coupons, redemption.coupon_id)
    if coupon is None:
        return None, None, ({"msg": "Coupon linked to redemption was not found."}, 400)

    if not coupon.is_active:
        return None, None, ({"msg": "Coupon linked to redemption is no longer active."}, 400)

    return coupon, redemption, None


@orders_controller.get("/", strict_slashes=False)
@api.validate(
    resp=Response(HTTP_200=List[OrderResponse], HTTP_403=GenericResponse),
    tags=["orders"],
)
@jwt_required()
def list_orders():
    """
    List all store orders.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    orders = db.session.scalars(select(Order).order_by(Order.id)).all()

    return _list_orders_response(orders), 200


@orders_controller.get("/me")
@api.validate(
    resp=Response(HTTP_200=List[OrderResponse], HTTP_403=GenericResponse),
    tags=["orders"],
)
@jwt_required()
def list_my_orders():
    """
    List orders from the logged user.
    """

    user_error = _require_user()
    if user_error:
        return user_error

    orders = db.session.scalars(
        select(Order).where(Order.user_id == current_user.id).order_by(Order.id)
    ).all()

    return _list_orders_response(orders), 200


@orders_controller.post("/", strict_slashes=False)
@api.validate(
    json=OrderMessage,
    resp=Response(
        HTTP_201=OrderResponse,
        HTTP_400=GenericResponse,
        HTTP_403=GenericResponse,
    ),
    tags=["orders"],
)
@jwt_required()
def create_order():
    """
    Create an order for the logged user.

    Loyalty flow:
    1. Validate dish.
    2. Validate active reward redemption if one is being used.
    3. Calculate subtotal, discount and final total.
    4. Add points automatically using the same dataset formula:
       combo orders earn 1.25x points, other categories earn 1x points.
    5. Store snapshot fields needed by the AI model.
    6. Mark reward redemption as used.
    """

    user_error = _require_user()
    if user_error:
        return user_error

    data = request.json

    dish = db.session.get(Dishe, data["dishe_id"])
    if dish is None:
        return {"msg": "Dish not found."}, 400

    quantity = int(data.get("quantity", 1))
    if quantity <= 0:
        return {"msg": "Quantity must be greater than zero."}, 400

    delivery_fee = float(data.get("delivery", 0.0) or 0.0)
    if delivery_fee < 0:
        return {"msg": "Delivery fee cannot be negative."}, 400

    order_rating = data.get("order_rating")
    if order_rating is not None:
        order_rating = float(order_rating)
        if order_rating < 1 or order_rating > 5:
            return {"msg": "Order rating must be between 1 and 5."}, 400

    coupon, redemption, reward_error = _validate_reward_for_order(
        data.get("reward_redemption_id"),
        data.get("coupon_id"),
    )
    if reward_error:
        return reward_error

    dish_price = float(dish.price or 0.0)
    subtotal = round(dish_price * quantity, 2)
    dish_category = _get_dish_category_name(dish)

    coupon_discount_value = calculate_coupon_discount_value(
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        coupon=coupon,
    )
    final_total = calculate_order_total(
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        discount_value=coupon_discount_value,
    )

    # Points use the dataset formula, not only int(final_total):
    # combo = round(net_value * 1.25), other categories = round(net_value).
    points_earned = apply_points_after_order(
        current_user,
        dish_price=subtotal,
        delivery_fee=delivery_fee,
        coupon_discount_value=coupon_discount_value,
        dish_category=dish_category,
    )
    points_balance_after_order = int(current_user.points or 0)

    if redemption is not None:
        mark_redemption_used(redemption)

    order = Order(
        user_id=current_user.id,
        dishe_id=data["dishe_id"],
        quantity=quantity,
        payment_method=data.get("payment_method", "cash"),
        period=data.get("period", "morning"),
        delivery=delivery_fee,
        coupon_id=coupon.id if coupon is not None else None,
        reward_redemption_id=redemption.id if redemption is not None else None,
        used_coupom=coupon is not None,
        dish_price=dish_price,
        coupon_discount_value=coupon_discount_value,
        points_earned=points_earned,
        points_balance_after_order=points_balance_after_order,
        order_rating=order_rating,
    )

    db.session.add(order)
    db.session.flush()

    order_history = OrderHistory(
        user_id=current_user.id,
        order_id=order.id,
        coupon_id=coupon.id if coupon is not None else None,
    )

    db.session.add(order_history)
    db.session.commit()

    return _order_to_response(order, dish.name), 201
