from datetime import datetime, timezone

from factory import db
from sqlalchemy import ForeignKey


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, ForeignKey("user.id"), nullable=False)
    dishe_id = db.Column(db.Integer, ForeignKey("dishe.id"), nullable=False)
    coupon_id = db.Column(db.Integer, ForeignKey("coupons.id"), nullable=True)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    payment_method = db.Column(db.String(32), nullable=False, default="cash")
    period = db.Column(db.String(16), nullable=False, default="morning")
    used_coupom = db.Column(db.Boolean, nullable=False, default=False)
    delivery = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __init__(self, **kwargs):
        kwargs.setdefault("quantity", 1)
        kwargs.setdefault("payment_method", "cash")
        kwargs.setdefault("period", "morning")
        kwargs.setdefault("used_coupom", kwargs.get("coupon_id") is not None)
        kwargs.setdefault("delivery", 0.0)
        super().__init__(**kwargs)

    @property
    def has_multiple_items(self) -> bool:
        return self.quantity > 1

    @property
    def is_morning(self) -> bool:
        return self.period == "morning"

    @property
    def is_afternoon(self) -> bool:
        return self.period == "afternoon"

    @property
    def is_lunch(self) -> bool:
        return self.period == "lunch"

    @property
    def is_dinner(self) -> bool:
        return self.period == "dinner"

    @property
    def normalized_payment_method(self) -> str:
        return self.payment_method.strip().lower()

    @property
    def has_coupon(self) -> bool:
        return self.used_coupom

    @property
    def is_delivery(self) -> bool:
        return self.delivery > 0

    @property
    def delivery_value(self) -> float:
        return float(self.delivery)

    def __repr__(self) -> str:
        return f"<Order {self.id} user={self.user_id} dishe={self.dishe_id}>"
