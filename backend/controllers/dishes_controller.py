from typing import List

from factory import api, db
from flask import Blueprint, request
from flask_jwt_extended import current_user, jwt_required
from pydantic import BaseModel
from sqlalchemy import select
from spectree import Response

from models import Dish_Categories, Dishe
from utils.response_schema import GenericResponse

dishes_controller = Blueprint("dishes_controller", __name__, url_prefix="/dishes")


class DishMessage(BaseModel):
    name: str
    price: float
    category_id: int | None = None


class DishResponse(BaseModel):
    id: int
    name: str
    price: float
    category_id: int | None
    category_name: str | None


def _dish_to_response(dish: Dishe, category: Dish_Categories | None = None) -> dict:
    return {
        "id": dish.id,
        "name": dish.name,
        "price": dish.price,
        "category_id": dish.category_id,
        "category_name": category.name if category is not None else None,
    }


def _require_admin():
    if not current_user.is_admin:
        return {"msg": "Admin permission is required."}, 403

    return None


def _find_dish_by_name(name: str, dish_id: int | None = None):
    query = select(Dishe).where(Dishe.name == name)

    if dish_id is not None:
        query = query.where(Dishe.id != dish_id)

    return db.session.scalars(query).first()


def _get_category(category_id: int | None):
    if category_id is None:
        return None

    return db.session.get(Dish_Categories, category_id)


def _get_category_name_map(category_ids: set[int]) -> dict[int, str]:
    if not category_ids:
        return {}

    categories = db.session.scalars(
        select(Dish_Categories).where(Dish_Categories.id.in_(category_ids))
    ).all()

    return {category.id: category.name for category in categories}


def _dish_list_response(dish: Dishe, category_name_map: dict[int, str]) -> dict:
    return {
        "id": dish.id,
        "name": dish.name,
        "price": dish.price,
        "category_id": dish.category_id,
        "category_name": category_name_map.get(dish.category_id),
    }


@dishes_controller.get("/", strict_slashes=False)
@api.validate(
    resp=Response(HTTP_200=List[DishResponse]),
    tags=["dishes"],
)
@jwt_required()
def list_dishes():
    """
    List dishes, optionally filtered by category.
    """

    category_id = request.args.get("category_id", type=int)
    query = select(Dishe).order_by(Dishe.id)

    if category_id is not None:
        query = query.where(Dishe.category_id == category_id)

    dishes = db.session.scalars(query).all()
    category_name_map = _get_category_name_map(
        {dish.category_id for dish in dishes if dish.category_id is not None}
    )

    return [_dish_list_response(dish, category_name_map) for dish in dishes], 200


@dishes_controller.get("/<int:dish_id>")
@api.validate(
    resp=Response(HTTP_200=DishResponse, HTTP_404=GenericResponse),
    tags=["dishes"],
)
@jwt_required()
def get_dish(dish_id: int):
    """
    Get a single dish.
    """

    dish = db.session.get(Dishe, dish_id)
    if dish is None:
        return {"msg": "Dish not found."}, 404

    category = _get_category(dish.category_id)

    return _dish_to_response(dish, category), 200


@dishes_controller.post("/", strict_slashes=False)
@api.validate(
    json=DishMessage,
    resp=Response(
        HTTP_201=DishResponse,
        HTTP_400=GenericResponse,
        HTTP_403=GenericResponse,
    ),
    tags=["dishes"],
)
@jwt_required()
def create_dish():
    """
    Create a dish.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    data = request.json

    if _find_dish_by_name(data["name"]):
        return {"msg": "Dish already exists."}, 400

    category = _get_category(data.get("category_id"))
    if data.get("category_id") is not None and category is None:
        return {"msg": "Dish category not found."}, 400

    dish = Dishe(
        name=data["name"],
        price=data["price"],
        category_id=data.get("category_id"),
    )

    db.session.add(dish)
    db.session.commit()

    return _dish_to_response(dish, category), 201


@dishes_controller.put("/<int:dish_id>")
@api.validate(
    json=DishMessage,
    resp=Response(
        HTTP_200=DishResponse,
        HTTP_400=GenericResponse,
        HTTP_403=GenericResponse,
        HTTP_404=GenericResponse,
    ),
    tags=["dishes"],
)
@jwt_required()
def update_dish(dish_id: int):
    """
    Update a dish.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    dish = db.session.get(Dishe, dish_id)
    if dish is None:
        return {"msg": "Dish not found."}, 404

    data = request.json

    if _find_dish_by_name(data["name"], dish_id):
        return {"msg": "Dish already exists."}, 400

    category = _get_category(data.get("category_id"))
    if data.get("category_id") is not None and category is None:
        return {"msg": "Dish category not found."}, 400

    dish.name = data["name"]
    dish.price = data["price"]
    dish.category_id = data.get("category_id")

    db.session.commit()

    return _dish_to_response(dish, category), 200


@dishes_controller.delete("/<int:dish_id>")
@api.validate(
    resp=Response(
        HTTP_200=GenericResponse,
        HTTP_403=GenericResponse,
        HTTP_404=GenericResponse,
    ),
    tags=["dishes"],
)
@jwt_required()
def delete_dish(dish_id: int):
    """
    Delete a dish.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    dish = db.session.get(Dishe, dish_id)
    if dish is None:
        return {"msg": "Dish not found."}, 404

    db.session.delete(dish)
    db.session.commit()

    return {"msg": "Dish deleted."}, 200
