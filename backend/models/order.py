from datetime import datetime, timezone

from factory import db
from sqlalchemy import ForeignKey


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, ForeignKey("user.id"), nullable=False)
    dishe_id = db.Column(db.Integer, ForeignKey("dishe.id"), nullable=False)
    coupon_id = db.Column(db.Integer, ForeignKey("coupons.id"), nullable=True)
    reward_redemption_id = db.Column(
        db.Integer,
        ForeignKey("reward_redemption.id"),
        nullable=True,
        index=True,
    )

    quantity = db.Column(db.Integer, nullable=False, default=1)
    payment_method = db.Column(db.String(32), nullable=False, default="cash")
    period = db.Column(db.String(16), nullable=False, default="morning")

    # Existing field kept for compatibility with the current project.
    # The dataset calls this "used_coupon", but the backend already used "used_coupom".
    used_coupom = db.Column(db.Boolean, nullable=False, default=False)

    # Delivery fee charged on the order.
    delivery = db.Column(db.Float, nullable=False, default=0.0)

    # Snapshot fields needed to rebuild AI training features later.
    # We store the dish price at order time so future menu edits do not change history.
    dish_price = db.Column(db.Float, nullable=False, default=0.0)
    coupon_discount_value = db.Column(db.Float, nullable=False, default=0.0)
    points_earned = db.Column(db.Integer, nullable=False, default=0)
    points_balance_after_order = db.Column(db.Integer, nullable=False, default=0)
    order_rating = db.Column(db.Float, nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __init__(self, **kwargs):
        kwargs.setdefault("quantity", 1)
        kwargs.setdefault("payment_method", "cash")
        kwargs.setdefault("period", "morning")
        kwargs.setdefault("used_coupom", kwargs.get("coupon_id") is not None)
        kwargs.setdefault("delivery", 0.0)
        kwargs.setdefault("dish_price", 0.0)
        kwargs.setdefault("coupon_discount_value", 0.0)
        kwargs.setdefault("points_earned", 0)
        kwargs.setdefault("points_balance_after_order", 0)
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
    def used_coupon(self) -> bool:
        """Alias using the same name as the training dataset."""
        return self.used_coupom

    @property
    def is_delivery(self) -> bool:
        return self.delivery > 0

    @property
    def delivery_value(self) -> float:
        return float(self.delivery)

    @property
    def subtotal(self) -> float:
        return round(float(self.dish_price or 0.0) * int(self.quantity or 1), 2)

    @property
    def final_total(self) -> float:
        return round(
            max(
                self.subtotal
                + float(self.delivery or 0.0)
                - float(self.coupon_discount_value or 0.0),
                0.0,
            ),
            2,
        )

    def __repr__(self) -> str:
        return f"<Order {self.id} user={self.user_id} dishe={self.dishe_id}>"
