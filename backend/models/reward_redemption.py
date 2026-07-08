from datetime import datetime, timezone

from factory import db
from sqlalchemy import ForeignKey


class RewardRedemption(db.Model):
    """
    Represents a reward/coupon that a user redeemed using points.

    status values:
    - active: the user redeemed it and can still use it in an order
    - used: the user already used it in an order
    - expired: the reward is no longer usable
    """

    __tablename__ = "reward_redemption"

    STATUS_ACTIVE = "active"
    STATUS_USED = "used"
    STATUS_EXPIRED = "expired"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, ForeignKey("user.id"), nullable=False, index=True)
    coupon_id = db.Column(db.Integer, ForeignKey("coupons.id"), nullable=False, index=True)
    status = db.Column(db.String(16), nullable=False, default=STATUS_ACTIVE, index=True)
    points_spent = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    used_at = db.Column(db.DateTime, nullable=True)

    @property
    def is_active(self) -> bool:
        return self.status == self.STATUS_ACTIVE

    @property
    def is_used(self) -> bool:
        return self.status == self.STATUS_USED

    def mark_used(self):
        self.status = self.STATUS_USED
        self.used_at = datetime.now(timezone.utc)

    def mark_expired(self):
        self.status = self.STATUS_EXPIRED

    def __repr__(self) -> str:
        return (
            f"<RewardRedemption id={self.id} user={self.user_id} "
            f"coupon={self.coupon_id} status={self.status}>"
        )
