from factory import db


class Coupons(db.Model):
    __tablename__ = "coupons"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(64), nullable=False, unique=True)
    description = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    points_required = db.Column(db.Integer, nullable=False, default=0)
    title = db.Column(db.String(64), nullable=False, unique=True)
    value = db.Column(db.Float, nullable=False, default=0.0)

    @property
    def normalized_code(self) -> str:
        return self.code.strip().upper()

    @property
    def display_title(self) -> str:
        return self.title.strip()

    def __repr__(self) -> str:
        return f"<Coupons {self.code}>"
