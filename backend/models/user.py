from factory import db
from datetime import datetime, timezone
from utils.response_schema import OrmBase
from werkzeug.security import check_password_hash, generate_password_hash


class User(db.Model):
    __tablename__ = "user"

    ROLE_ADMIN = "adm"
    ROLE_USER = "usuario"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(128), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256))
    role = db.Column(db.String(16), nullable=False, default=ROLE_USER)

    name = db.Column(db.String(64), nullable=False, index=True)
    points = db.Column(db.Integer, default=0)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    @property
    def password(self):
        raise AttributeError("Password is not a readable attribute")

    @password.setter
    def password(self, password: str):
        self.password_hash = generate_password_hash(password)

    @property
    def has_password(self) -> bool:
        return bool(self.password_hash)

    @property
    def display_name(self) -> str:
        return self.name.strip()

    @property
    def is_admin(self) -> bool:
        return self.role == self.ROLE_ADMIN

    def verify_password(self, password: str):
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<User {self.email}>"


class UserResponse(OrmBase):
    email: str
    role: str
    name: str
    points: int
    created_at: datetime
