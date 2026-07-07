from factory import db


class Coupons(db.Model):
    __tablename__ = "coupons"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), nullable=False, unique=True)
    title = db.Column(db.String(64), nullable=False, unique=True)

    @property
    def normalized_code(self) -> str:
        return self.code.strip().upper()

    @property
    def display_title(self) -> str:
        return self.title.strip()

    def __repr__(self) -> str:
        return f"<Coupons {self.code}>"
