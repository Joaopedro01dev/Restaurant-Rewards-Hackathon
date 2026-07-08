from datetime import datetime
from typing import List

from factory import api, db
from flask import Blueprint, request
from flask_jwt_extended import current_user, jwt_required
from pydantic import BaseModel
from sqlalchemy import select
from spectree import Response

from models import Coupons, Dishe, Order, OrderHistory
from utils.response_schema import GenericResponse

orders_controller = Blueprint("orders_controller", __name__, url_prefix="/orders")


class OrderMessage(BaseModel):
    dishe_id: int
    quantity: int = 1
    payment_method: str = "cash"
    period: str = "morning"
    delivery: float = 0.0
    coupon_id: int | None = None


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
    used_coupom: bool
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
        "delivery": order.delivery,
        "coupon_id": order.coupon_id,
        "used_coupom": order.used_coupom,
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


def _list_orders_response(orders: list[Order]) -> list[dict]:
    dish_name_map = _get_dish_name_map({order.dishe_id for order in orders})

    return [
        _order_to_response(order, dish_name_map.get(order.dishe_id, ""))
        for order in orders
    ]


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
    """

    user_error = _require_user()
    if user_error:
        return user_error

    data = request.json

    dish = db.session.get(Dishe, data["dishe_id"])
    if dish is None:
        return {"msg": "Dish not found."}, 400

    coupon = None
    if data.get("coupon_id") is not None:
        coupon = db.session.get(Coupons, data["coupon_id"])
        if coupon is None:
            return {"msg": "Coupon not found."}, 400

    order = Order(
        user_id=current_user.id,
        dishe_id=data["dishe_id"],
        quantity=data["quantity"],
        payment_method=data["payment_method"],
        period=data["period"],
        delivery=data["delivery"],
        coupon_id=data.get("coupon_id"),
        used_coupom=coupon is not None,
    )

    db.session.add(order)
    db.session.flush()

    order_history = OrderHistory(
        user_id=current_user.id,
        order_id=order.id,
        coupon_id=data.get("coupon_id"),
    )

    db.session.add(order_history)
    db.session.commit()

    return _order_to_response(order, dish.name), 201
