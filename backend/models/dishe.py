from factory import db
from sqlalchemy import ForeignKey


class Dishe(db.Model):
    __tablename__ = "dishe"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), unique=True, nullable=False)
    category_id = db.Column(db.Integer, ForeignKey("dish_categories.id"))
    price = db.Column(db.Float, nullable=False, default=0.0)

    @property
    def has_category(self) -> bool:
        return self.category_id is not None

    @property
    def is_free(self) -> bool:
        return self.price <= 0

    def __repr__(self) -> str:
        return f"<Dishe {self.name}>"
