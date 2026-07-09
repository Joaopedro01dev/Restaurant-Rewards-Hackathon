from typing import Any

from factory import api
from flask import Blueprint, request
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
    if (current_user.role != current_user.ROLE_ADMIN) and (current_user.role != current_user.ROLE_USER):
        return {"msg": "User permission is required."}, 403
    return None


def _parse_top_k() -> int | None:
    """
    Default behavior: return top 3 recommendations.

    Query options:
    - /recommendations/me              -> top 3
    - /recommendations/me?top_k=5      -> top 5
    - /recommendations/me?include_all=true -> all reward classes
    """

    include_all = request.args.get("include_all", "false").strip().lower()
    if include_all in {"1", "true", "yes", "sim"}:
        return None

    raw_top_k = request.args.get("top_k", "3")
    try:
        top_k = int(raw_top_k)
    except ValueError:
        top_k = 3

    return max(1, min(top_k, 8))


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

    The frontend should usually render ranked_rewards as the 3 personalized
    options. Each option already includes its status:
    - available
    - locked_not_enough_points
    - already_active
    - unavailable_in_catalog
    """

    user_error = _require_user()
    if user_error:
        return user_error

    try:
        return get_recommendations_for_user(current_user, top_k=_parse_top_k()), 200
    except UserHasNoOrdersError:
        return {"msg": "User has no order history yet."}, 404
    except ModelNotFoundError as exc:
        return {"msg": str(exc)}, 503
    except RecommendationError as exc:
        return {"msg": str(exc)}, 503
