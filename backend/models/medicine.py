
from extensions import db


class MedicineBatch(db.Model):
    __tablename__ = "medicine_batches"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(120),
        nullable=False
    )

    batch_number = db.Column(
        db.String(80),
        nullable=False
    )

    quantity = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    minimum_stock = db.Column(
        db.Integer,
        nullable=False,
        default=10
    )

    expiry_date = db.Column(
        db.Date,
        nullable=False
    )

    pharmacy_id = db.Column(
        db.Integer,
        db.ForeignKey("pharmacies.id"),
        nullable=False
    )

    pharmacy = db.relationship(
        "Pharmacy",
        back_populates="medicines"
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    __table_args__ = (
        db.UniqueConstraint(
            "pharmacy_id",
            "batch_number",
            name="unique_pharmacy_batch"
        ),
    )
