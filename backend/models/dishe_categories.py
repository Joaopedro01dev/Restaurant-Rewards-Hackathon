from factory import db


class Dish_Categories(db.Model):
    __tablename__ = "dish_categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False, unique=True)

    @property
    def display_name(self) -> str:
        return self.name.strip()

    @property
    def normalized_name(self) -> str:
        return self.name.strip().lower()

    def __repr__(self) -> str:
        return f"<Dishe Categorie {self.name}>"
