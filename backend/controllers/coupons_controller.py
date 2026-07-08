from datetime import datetime
from typing import List

from factory import api, db
from flask import Blueprint, request
from flask_jwt_extended import current_user, jwt_required
from pydantic import BaseModel
from sqlalchemy import or_, select
from spectree import Response

from models import Coupons, RewardRedemption
from services.loyalty_service import (
    AlreadyRedeemedError,
    NotEnoughPointsError,
    redeem_reward,
)
from utils.response_schema import GenericResponse

coupons_controller = Blueprint("coupons_controller", __name__, url_prefix="/coupons")


class CouponMessage(BaseModel):
    code: str
    title: str
    description: str | None = None
    value: float = 0.0
    points_required: int
    reward_type: str
    is_active: bool = True


class CouponResponse(BaseModel):
    id: int
    code: str
    title: str
    description: str | None = None
    value: float
    points_required: int
    reward_type: str
    is_active: bool
    can_use: bool
    already_active: bool = False


class RedeemedCouponResponse(BaseModel):
    redemption_id: int
    coupon_id: int
    code: str
    title: str
    description: str | None = None
    value: float
    points_required: int
    reward_type: str
    status: str
    points_spent: int
    created_at: datetime
    used_at: datetime | None = None


def _require_admin():
    if not current_user.is_admin:
        return {"msg": "Admin permission is required."}, 403

    return None


def _require_user():
    if current_user.role != current_user.ROLE_USER:
        return {"msg": "User permission is required."}, 403

    return None


def _normalize_reward_type(reward_type: str) -> str:
    return reward_type.strip().lower()


def _active_redemption_coupon_ids(user_id: int) -> set[int]:
    redemptions = db.session.scalars(
        select(RewardRedemption)
        .where(RewardRedemption.user_id == user_id)
        .where(RewardRedemption.status == RewardRedemption.STATUS_ACTIVE)
    ).all()

    return {redemption.coupon_id for redemption in redemptions}


def _coupon_to_response(coupon: Coupons) -> dict:
    user_points = int(current_user.points or 0)
    active_coupon_ids = _active_redemption_coupon_ids(current_user.id)

    return {
        "id": coupon.id,
        "code": coupon.code,
        "title": coupon.title,
        "description": coupon.description,
        "value": float(coupon.value or 0.0),
        "points_required": int(coupon.points_required or 0),
        "reward_type": coupon.reward_type,
        "is_active": bool(coupon.is_active),
        "can_use": bool(coupon.is_active) and user_points >= int(coupon.points_required or 0),
        "already_active": coupon.id in active_coupon_ids,
    }


def _redemption_to_response(redemption: RewardRedemption, coupon: Coupons) -> dict:
    return {
        "redemption_id": redemption.id,
        "coupon_id": coupon.id,
        "code": coupon.code,
        "title": coupon.title,
        "description": coupon.description,
        "value": float(coupon.value or 0.0),
        "points_required": int(coupon.points_required or 0),
        "reward_type": coupon.reward_type,
        "status": redemption.status,
        "points_spent": int(redemption.points_spent or 0),
        "created_at": redemption.created_at,
        "used_at": redemption.used_at,
    }


def _find_conflicting_coupon(
    code: str,
    title: str,
    reward_type: str,
    coupon_id: int | None = None,
):
    query = select(Coupons).where(
        or_(
            Coupons.code == code,
            Coupons.title == title,
            Coupons.reward_type == _normalize_reward_type(reward_type),
        )
    )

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
    List the restaurant reward catalog.

    Admins see active and inactive rewards.
    Customers only see active rewards.
    """

    query = select(Coupons).order_by(Coupons.id)

    if not current_user.is_admin:
        query = query.where(Coupons.is_active.is_(True))

    coupons = db.session.scalars(query).all()

    return [_coupon_to_response(coupon) for coupon in coupons], 200


@coupons_controller.get("/available")
@api.validate(
    resp=Response(HTTP_200=List[CouponResponse], HTTP_403=GenericResponse),
    tags=["coupons"],
)
@jwt_required()
def list_available_coupons():
    """
    List active rewards the logged customer has enough points to redeem.
    """

    user_error = _require_user()
    if user_error:
        return user_error

    user_points = int(current_user.points or 0)
    coupons = db.session.scalars(
        select(Coupons)
        .where(Coupons.is_active.is_(True))
        .where(Coupons.points_required <= user_points)
        .order_by(Coupons.points_required.asc(), Coupons.id.asc())
    ).all()

    return [_coupon_to_response(coupon) for coupon in coupons], 200


@coupons_controller.get("/me")
@api.validate(
    resp=Response(HTTP_200=List[RedeemedCouponResponse], HTTP_403=GenericResponse),
    tags=["coupons"],
)
@jwt_required()
def list_my_coupons():
    """
    List active rewards already redeemed by the logged customer.

    This route now means "my active coupons", not "coupons I can afford".
    Use GET /coupons/available for affordable rewards.
    """

    user_error = _require_user()
    if user_error:
        return user_error

    redemptions = db.session.scalars(
        select(RewardRedemption)
        .where(RewardRedemption.user_id == current_user.id)
        .where(RewardRedemption.status == RewardRedemption.STATUS_ACTIVE)
        .order_by(RewardRedemption.created_at.desc())
    ).all()

    coupon_ids = {redemption.coupon_id for redemption in redemptions}
    coupons = []
    if coupon_ids:
        coupons = db.session.scalars(select(Coupons).where(Coupons.id.in_(coupon_ids))).all()

    coupon_map = {coupon.id: coupon for coupon in coupons}

    return [
        _redemption_to_response(redemption, coupon_map[redemption.coupon_id])
        for redemption in redemptions
        if redemption.coupon_id in coupon_map
    ], 200


@coupons_controller.post("/<int:coupon_id>/redeem")
@api.validate(
    resp=Response(
        HTTP_201=RedeemedCouponResponse,
        HTTP_400=GenericResponse,
        HTTP_403=GenericResponse,
        HTTP_404=GenericResponse,
    ),
    tags=["coupons"],
)
@jwt_required()
def redeem_coupon(coupon_id: int):
    """
    Redeem a reward using customer points.

    Flow:
    1. Check reward exists and is active.
    2. Check user has enough points.
    3. Check user does not already have the same active reward.
    4. Deduct points.
    5. Create RewardRedemption with status='active'.
    """

    user_error = _require_user()
    if user_error:
        return user_error

    coupon = db.session.get(Coupons, coupon_id)
    if coupon is None:
        return {"msg": "Coupon not found."}, 404

    if not coupon.is_active:
        return {"msg": "Coupon is not active."}, 400

    try:
        redemption = redeem_reward(current_user, coupon)
        db.session.commit()
    except NotEnoughPointsError as exc:
        db.session.rollback()
        return {"msg": str(exc)}, 400
    except AlreadyRedeemedError as exc:
        db.session.rollback()
        return {"msg": str(exc)}, 400

    return _redemption_to_response(redemption, coupon), 201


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
    Create a reward in the restaurant catalog.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    data = request.json
    reward_type = _normalize_reward_type(data["reward_type"])

    if _find_conflicting_coupon(data["code"], data["title"], reward_type):
        return {"msg": "Coupon code, title or reward_type already exists."}, 400

    coupon = Coupons(
        code=data["code"],
        title=data["title"],
        description=data.get("description"),
        value=data.get("value", 0.0),
        points_required=data["points_required"],
        reward_type=reward_type,
        is_active=data.get("is_active", True),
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
    Update a reward in the restaurant catalog.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    coupon = db.session.get(Coupons, coupon_id)
    if coupon is None:
        return {"msg": "Coupon not found."}, 404

    data = request.json
    reward_type = _normalize_reward_type(data["reward_type"])

    if _find_conflicting_coupon(data["code"], data["title"], reward_type, coupon_id):
        return {"msg": "Coupon code, title or reward_type already exists."}, 400

    coupon.code = data["code"]
    coupon.title = data["title"]
    coupon.description = data.get("description")
    coupon.value = data.get("value", 0.0)
    coupon.points_required = data["points_required"]
    coupon.reward_type = reward_type
    coupon.is_active = data.get("is_active", True)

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
    Disable a reward instead of hard deleting it.

    Soft delete is safer because previous orders and redemptions may reference it.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    coupon = db.session.get(Coupons, coupon_id)
    if coupon is None:
        return {"msg": "Coupon not found."}, 404

    coupon.is_active = False
    db.session.commit()

    return {"msg": "Coupon disabled."}, 200
