from factory import db


class Coupons(db.Model):
    """
    Reward/coupon catalog created by the restaurant.

    reward_type is the stable label used by the AI model. Examples:
    - discount_5_percent
    - discount_10_percent
    - discount_25_percent
    - free_delivery
    - free_drink
    - free_dessert
    - free_side_dish
    - combo_upgrade
    """

    __tablename__ = "coupons"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(64), nullable=False, unique=True)
    title = db.Column(db.String(64), nullable=False, unique=True)
    description = db.Column(db.String(255), nullable=True)
    value = db.Column(db.Float, nullable=False, default=0.0)
    points_required = db.Column(db.Integer, nullable=False, default=0)
    reward_type = db.Column(db.String(32), nullable=False, unique=True, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    @property
    def normalized_code(self) -> str:
        return self.code.strip().upper()

    @property
    def normalized_reward_type(self) -> str:
        return self.reward_type.strip().lower()

    @property
    def display_title(self) -> str:
        return self.title.strip()

    @property
    def is_percentage_discount(self) -> bool:
        return self.normalized_reward_type.startswith("discount_")

    def __repr__(self) -> str:
        return f"<Coupons {self.code} reward_type={self.reward_type}>"
