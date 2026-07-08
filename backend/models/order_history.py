from datetime import datetime, timezone

from factory import db
from sqlalchemy import ForeignKey


class OrderHistory(db.Model):
    __tablename__ = "order_history"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, ForeignKey("user.id"), nullable=False)
    order_id = db.Column(db.Integer, ForeignKey("orders.id"), nullable=False)
    coupon_id = db.Column(db.Integer, ForeignKey("coupons.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    @property
    def used_coupon(self) -> bool:
        return self.coupon_id is not None

    def __repr__(self) -> str:
        return f"<OrderHistory user={self.user_id} order={self.order_id}>"
