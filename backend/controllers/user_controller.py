from typing import List

from factory import api, db
from flask import Blueprint
from flask_jwt_extended import current_user, jwt_required
from pydantic import BaseModel
from sqlalchemy import select
from spectree import Response

from models import User
from models.user import UserResponse
from utils.response_schema import GenericResponse

user_controller = Blueprint("user_controller", __name__, url_prefix="/users")


class RankingUserResponse(BaseModel):
    id: int
    name: str
    points: int


def _require_admin():
    if not current_user.is_admin:
        return {"msg": "Admin permission is required."}, 403

    return None


@user_controller.get("/me")
@api.validate(
    resp=Response(HTTP_200=UserResponse, HTTP_404=GenericResponse), tags=["users"]
)
@jwt_required()
def get_user():
    """
    Get logged user.
    """

    response = UserResponse.model_validate(current_user).to_response_dict()

    return response, 200


@user_controller.get("/ranking")
@api.validate(
    resp=Response(
        HTTP_200=List[RankingUserResponse],
        HTTP_403=GenericResponse,
    ),
    tags=["users"],
)
@jwt_required()
def get_customer_ranking():
    """
    Return the top 5 customers by current points balance.

    This supports the optional challenge requirement where the restaurant/admin
    can see its most loyal customers.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    users = db.session.scalars(
        select(User)
        .where(User.role == User.ROLE_USER)
        .order_by(User.points.desc(), User.name.asc())
        .limit(5)
    ).all()

    return [
        {
            "id": user.id,
            "name": user.name,
            "points": int(user.points or 0),
        }
        for user in users
    ], 200
