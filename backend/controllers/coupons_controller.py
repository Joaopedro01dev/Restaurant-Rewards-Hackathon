from typing import List

from factory import api, db
from flask import Blueprint, request
from flask_jwt_extended import current_user, jwt_required
from pydantic import BaseModel
from sqlalchemy import or_, select
from spectree import Response

from models import Coupons
from utils.response_schema import GenericResponse

coupons_controller = Blueprint("coupons_controller", __name__, url_prefix="/coupons")


class CouponMessage(BaseModel):
    code: str
    title: str
    value: float
    points_required: int


class CouponResponse(BaseModel):
    id: int
    code: str
    title: str
    value: float
    points_required: int
    can_use: bool


def _coupon_to_response(coupon: Coupons) -> dict:
    user_points = current_user.points or 0

    return {
        "id": coupon.id,
        "code": coupon.code,
        "title": coupon.title,
        "value": coupon.value,
        "points_required": coupon.points_required,
        "can_use": user_points >= coupon.points_required,
    }


def _require_admin():
    if not current_user.is_admin:
        return {"msg": "Admin permission is required."}, 403

    return None


def _find_conflicting_coupon(code: str, title: str, coupon_id: int | None = None):
    query = select(Coupons).where(or_(Coupons.code == code, Coupons.title == title))

    if coupon_id is not None:
        query = query.where(Coupons.id != coupon_id)

    return db.session.scalars(query).first()


@coupons_controller.get("/", strict_slashes=False)
@api.validate(
    resp=Response(HTTP_200=List[CouponResponse]),
    tags=["coupons"],
)
@jwt_required()
def list_coupons():
    """
    List all coupons.
    """

    coupons = db.session.scalars(select(Coupons).order_by(Coupons.id)).all()

    return [_coupon_to_response(coupon) for coupon in coupons], 200


@coupons_controller.get("/me")
@api.validate(
    resp=Response(HTTP_200=List[CouponResponse]),
    tags=["coupons"],
)
@jwt_required()
def list_my_coupons():
    """
    List coupons the logged user can use.
    """

    user_points = current_user.points or 0
    coupons = db.session.scalars(
        select(Coupons)
        .where(Coupons.points_required <= user_points)
        .order_by(Coupons.id)
    ).all()

    return [_coupon_to_response(coupon) for coupon in coupons], 200


@coupons_controller.post("/", strict_slashes=False)
@api.validate(
    json=CouponMessage,
    resp=Response(
        HTTP_201=CouponResponse,
        HTTP_400=GenericResponse,
        HTTP_403=GenericResponse,
    ),
    tags=["coupons"],
)
@jwt_required()
def create_coupon():
    """
    Create a coupon.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    data = request.json

    if _find_conflicting_coupon(data["code"], data["title"]):
        return {"msg": "Coupon code or title already exists."}, 400

    coupon = Coupons(
        code=data["code"],
        title=data["title"],
        value=data["value"],
        points_required=data["points_required"],
    )

    db.session.add(coupon)
    db.session.commit()

    return _coupon_to_response(coupon), 201


@coupons_controller.put("/<int:coupon_id>")
@api.validate(
    json=CouponMessage,
    resp=Response(
        HTTP_200=CouponResponse,
        HTTP_400=GenericResponse,
        HTTP_403=GenericResponse,
        HTTP_404=GenericResponse,
    ),
    tags=["coupons"],
)
@jwt_required()
def update_coupon(coupon_id: int):
    """
    Update a coupon.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    coupon = db.session.get(Coupons, coupon_id)
    if coupon is None:
        return {"msg": "Coupon not found."}, 404

    data = request.json

    if _find_conflicting_coupon(data["code"], data["title"], coupon_id):
        return {"msg": "Coupon code or title already exists."}, 400

    coupon.code = data["code"]
    coupon.title = data["title"]
    coupon.value = data["value"]
    coupon.points_required = data["points_required"]

    db.session.commit()

    return _coupon_to_response(coupon), 200


@coupons_controller.delete("/<int:coupon_id>")
@api.validate(
    resp=Response(
        HTTP_200=GenericResponse,
        HTTP_403=GenericResponse,
        HTTP_404=GenericResponse,
    ),
    tags=["coupons"],
)
@jwt_required()
def delete_coupon(coupon_id: int):
    """
    Delete a coupon.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    coupon = db.session.get(Coupons, coupon_id)
    if coupon is None:
        return {"msg": "Coupon not found."}, 404

    db.session.delete(coupon)
    db.session.commit()

    return {"msg": "Coupon deleted."}, 200
