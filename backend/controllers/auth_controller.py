from factory import api, db
from sqlalchemy import select
from pydantic import BaseModel
from spectree import Response

from flask import Blueprint, request
from flask_jwt_extended import create_access_token

from models import User
from models.user import UserResponse
from utils.response_schema import GenericResponse

auth_controller = Blueprint("auth_controller", __name__, url_prefix="/auth")


class LoginMessage(BaseModel):
    email: str
    password: str


class LoginResponseMessage(BaseModel):
    access_token: str


class RegisterMessage(BaseModel):
    name: str
    email: str
    password: str


class RegisterResponseMessage(BaseModel):
    access_token: str
    user: UserResponse


def _normalize_email(email: str) -> str:
    return email.strip().lower()


@auth_controller.post("/register")
@api.validate(
    json=RegisterMessage,
    resp=Response(
        HTTP_201=RegisterResponseMessage,
        HTTP_400=GenericResponse,
    ),
    tags=["auth"],
    security={},
)
def register():
    """
    Create a customer account.

    Public registration always creates a normal customer account. Admin users
    should be created manually or through a protected seed/admin flow.
    """

    data = request.json

    name = data.get("name", "").strip()
    email = _normalize_email(data.get("email", ""))
    password = data.get("password", "")

    if not name:
        return {"msg": "Name is required."}, 400

    if not email:
        return {"msg": "Email is required."}, 400

    if len(password) < 6:
        return {"msg": "Password must have at least 6 characters."}, 400

    existing_user = db.session.scalars(select(User).filter_by(email=email)).first()
    if existing_user is not None:
        return {"msg": "Email is already registered."}, 400

    user = User(
        name=name,
        email=email,
        role=User.ROLE_USER,
        points=0,
    )
    user.password = password

    db.session.add(user)
    db.session.commit()

    return {
        "access_token": create_access_token(identity=user.email, expires_delta=None),
        "user": UserResponse.model_validate(user).to_response_dict(),
    }, 201


@auth_controller.post("/login")
@api.validate(
    json=LoginMessage,
    resp=Response(HTTP_200=LoginResponseMessage, HTTP_401=GenericResponse),
    tags=["auth"],
    security={},
)
def login():
    """
    Login in the system.
    """

    data = request.json
    email = _normalize_email(data.get("email", ""))

    user = db.session.scalars(select(User).filter_by(email=email)).first()

    if user and user.verify_password(data["password"]):
        return {
            "access_token": create_access_token(identity=user.email, expires_delta=None)
        }

    return {"msg": "Email and password do not match."}, 401
