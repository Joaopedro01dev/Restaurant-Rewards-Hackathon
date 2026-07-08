from typing import Any

from factory import api
from flask import Blueprint
from flask_jwt_extended import current_user, jwt_required
from pydantic import BaseModel
from spectree import Response

from services.recommender_service import (
    ModelNotFoundError,
    RecommendationError,
    UserHasNoOrdersError,
    get_recommendations_for_user,
)
from utils.response_schema import GenericResponse

recommendations_controller = Blueprint(
    "recommendations_controller",
    __name__,
    url_prefix="/recommendations",
)


class RewardRecommendationResponse(BaseModel):
    reward_type: str
    coupon_id: int | None = None
    title: str
    probability: float
    points_required: int | None = None
    status: str


class RecommendationResponse(BaseModel):
    customer_id: int
    points: int
    best_available_reward: RewardRecommendationResponse | None = None
    ranked_rewards: list[RewardRecommendationResponse]
    explanation: list[str]


def _require_user():
    if current_user.role != current_user.ROLE_USER:
        return {"msg": "User permission is required."}, 403
    return None


@recommendations_controller.get("/me")
@api.validate(
    resp=Response(
        HTTP_200=RecommendationResponse,
        HTTP_403=GenericResponse,
        HTTP_404=GenericResponse,
        HTTP_503=GenericResponse,
    ),
    tags=["recommendations"],
)
@jwt_required()
def recommend_for_me():
    """
    Return AI-ranked rewards for the logged customer.
    """

    user_error = _require_user()
    if user_error:
        return user_error

    try:
        return get_recommendations_for_user(current_user), 200
    except UserHasNoOrdersError:
        return {"msg": "User has no order history yet."}, 404
    except ModelNotFoundError as exc:
        return {"msg": str(exc)}, 503
    except RecommendationError as exc:
        return {"msg": str(exc)}, 503
