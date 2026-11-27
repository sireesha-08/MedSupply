
from extensions import db


class StockTransfer(db.Model):
    __tablename__ = "stock_transfers"

    id = db.Column(db.Integer, primary_key=True)

    source_batch_id = db.Column(
        db.Integer,
        db.ForeignKey("medicine_batches.id"),
        nullable=False
    )

    destination_pharmacy_id = db.Column(
        db.Integer,
        db.ForeignKey("pharmacies.id"),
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

    requested_at = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    source_batch = db.relationship(
        "MedicineBatch"
    )

    destination_pharmacy = db.relationship(
        "Pharmacy"
    )
