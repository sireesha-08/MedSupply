
from extensions import db


class PurchaseOrder(db.Model):
    __tablename__ = "purchase_orders"

    id = db.Column(db.Integer, primary_key=True)

    pharmacy_id = db.Column(
        db.Integer,
        db.ForeignKey("pharmacies.id"),
        nullable=False
    )

    supplier_id = db.Column(
        db.Integer,
        db.ForeignKey("suppliers.id"),
        nullable=False
    )

    medicine_name = db.Column(
        db.String(120),
        nullable=False
    )

    quantity = db.Column(
        db.Integer,
        nullable=False
    )

    status = db.Column(
        db.String(30),
        default="Pending"
    )

    order_date = db.Column(
        db.Date,
        server_default=db.func.current_date()
    )

    supplier = db.relationship(
        "Supplier",
        back_populates="orders"
    )

    pharmacy = db.relationship("Pharmacy")
