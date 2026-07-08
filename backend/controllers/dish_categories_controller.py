from typing import List

from factory import api, db
from flask import Blueprint, request
from flask_jwt_extended import current_user, jwt_required
from pydantic import BaseModel
from sqlalchemy import select
from spectree import Response

from models import Dish_Categories
from utils.response_schema import GenericResponse

dish_categories_controller = Blueprint("dish_categories_controller", __name__, url_prefix="/dish-categories")


class DishCategoryMessage(BaseModel):
    name: str


class DishCategoryResponse(BaseModel):
    id: int
    name: str


def _category_to_response(category: Dish_Categories) -> dict:
    return {
        "id": category.id,
        "name": category.name,
    }


def _require_admin():
    if not current_user.is_admin:
        return {"msg": "Admin permission is required."}, 403

    return None


def _find_category_by_name(name: str, category_id: int | None = None):
    query = select(Dish_Categories).where(Dish_Categories.name == name)

    if category_id is not None:
        query = query.where(Dish_Categories.id != category_id)

    return db.session.scalars(query).first()


@dish_categories_controller.get("/", strict_slashes=False)
@api.validate(
    resp=Response(HTTP_200=List[DishCategoryResponse], HTTP_403=GenericResponse),
    tags=["dish-categories"],
)
@jwt_required()
def list_dish_categories():
    """
    List dish categories.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    categories = db.session.scalars(
        select(Dish_Categories).order_by(Dish_Categories.id)
    ).all()

    return [_category_to_response(category) for category in categories], 200


@dish_categories_controller.post("/", strict_slashes=False)
@api.validate(
    json=DishCategoryMessage,
    resp=Response(
        HTTP_201=DishCategoryResponse,
        HTTP_400=GenericResponse,
        HTTP_403=GenericResponse,
    ),
    tags=["dish-categories"],
)
@jwt_required()
def create_dish_category():
    """
    Create a dish category.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    data = request.json

    if _find_category_by_name(data["name"]):
        return {"msg": "Dish category already exists."}, 400

    category = Dish_Categories(name=data["name"])

    db.session.add(category)
    db.session.commit()

    return _category_to_response(category), 201


@dish_categories_controller.put("/<int:category_id>")
@api.validate(
    json=DishCategoryMessage,
    resp=Response(
        HTTP_200=DishCategoryResponse,
        HTTP_400=GenericResponse,
        HTTP_403=GenericResponse,
        HTTP_404=GenericResponse,
    ),
    tags=["dish-categories"],
)
@jwt_required()
def update_dish_category(category_id: int):
    """
    Update a dish category.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    category = db.session.get(Dish_Categories, category_id)
    if category is None:
        return {"msg": "Dish category not found."}, 404

    data = request.json

    if _find_category_by_name(data["name"], category_id):
        return {"msg": "Dish category already exists."}, 400

    category.name = data["name"]
    db.session.commit()

    return _category_to_response(category), 200


@dish_categories_controller.delete("/<int:category_id>")
@api.validate(
    resp=Response(
        HTTP_200=GenericResponse,
        HTTP_403=GenericResponse,
        HTTP_404=GenericResponse,
    ),
    tags=["dish-categories"],
)
@jwt_required()
def delete_dish_category(category_id: int):
    """
    Delete a dish category.
    """

    admin_error = _require_admin()
    if admin_error:
        return admin_error

    category = db.session.get(Dish_Categories, category_id)
    if category is None:
        return {"msg": "Dish category not found."}, 404

    db.session.delete(category)
    db.session.commit()

    return {"msg": "Dish category deleted."}, 200
