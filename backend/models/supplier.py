
from extensions import db


class Supplier(db.Model):
    __tablename__ = "suppliers"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(120),
        nullable=False
    )

    email = db.Column(db.String(120))

    phone = db.Column(db.String(20))

    address = db.Column(db.String(250))

    orders = db.relationship(
        "PurchaseOrder",
        back_populates="supplier"
    )
