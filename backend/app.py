
from pathlib import Path
import re
import sqlite3
from datetime import date

from flask import Flask, jsonify, request
from flask_cors import CORS

from config import Config
from extensions import db
from models import (
    Pharmacy,
    MedicineBatch,
    Supplier,
    PurchaseOrder,
    StockTransfer,
)

# --------------------------------------------------
# PATHS AND FLASK CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
BACKEND = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"

app = Flask(
    __name__,
    static_folder=str(FRONTEND),
    static_url_path=""
)

app.config.from_object(Config)

# Keep the existing local SQLite database.
app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + str(BACKEND / "medsupply.db").replace("\\", "/")
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

CORS(app)
db.init_app(app)


# --------------------------------------------------
# PHARMACY HELPER
# --------------------------------------------------

def get_or_create_pharmacy(name):
    name = (name or "My Pharmacy").strip()

    pharmacy = Pharmacy.query.filter_by(name=name).first()

    if pharmacy:
        return pharmacy

    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")

    pharmacy = Pharmacy(
        name=name,
        location="Not specified",
        email=f"{slug or 'pharmacy'}@medsupply.local",
        phone="Not specified",
    )

    db.session.add(pharmacy)
    db.session.flush()

    return pharmacy


# --------------------------------------------------
# DATABASE MIGRATION
# --------------------------------------------------

def migrate_existing_database():
    """Safely link old medicine rows to pharmacies without violating uniqueness."""
    database_path = BACKEND / "medsupply.db"

    if not database_path.exists():
        return

    connection = sqlite3.connect(str(database_path))

    try:
        columns = connection.execute(
            "PRAGMA table_info(medicine_batches)"
        ).fetchall()

        if not columns:
            return

        column_names = [column[1] for column in columns]

        if "pharmacy_id" not in column_names:
            connection.execute(
                "ALTER TABLE medicine_batches "
                "ADD COLUMN pharmacy_id INTEGER"
            )
            connection.commit()

        if "pharmacy" in column_names:
            batches = connection.execute(
                "SELECT id, pharmacy, batch_number "
                "FROM medicine_batches "
                "WHERE pharmacy_id IS NULL"
            ).fetchall()
        else:
            batches = connection.execute(
                "SELECT id, NULL, batch_number "
                "FROM medicine_batches "
                "WHERE pharmacy_id IS NULL"
            ).fetchall()
    finally:
        connection.close()

    for batch_id, pharmacy_name, batch_number in batches:
        pharmacy = get_or_create_pharmacy(
            pharmacy_name or "My Pharmacy"
        )

        # The database enforces unique (pharmacy_id, batch_number).
        # If a legacy row conflicts, give that row its own legacy pharmacy
        # rather than deleting or overwriting any medicine record.
        duplicate = MedicineBatch.query.filter_by(
            pharmacy_id=pharmacy.id,
            batch_number=batch_number
        ).first()

        if duplicate and duplicate.id != batch_id:
            legacy_name = f"{pharmacy.name} - Legacy Batch {batch_id}"
            pharmacy = get_or_create_pharmacy(legacy_name)

        db.session.execute(
            db.text(
                "UPDATE medicine_batches "
                "SET pharmacy_id = :pharmacy_id "
                "WHERE id = :batch_id AND pharmacy_id IS NULL"
            ),
            {
                "pharmacy_id": pharmacy.id,
                "batch_id": batch_id,
            }
        )

    db.session.commit()


# --------------------------------------------------
# MEDICINE SERIALIZER
# --------------------------------------------------

def medicine_to_dict(medicine):
    today = date.today()

    expiry = medicine.expiry_date
    days_left = (expiry - today).days if expiry else None

    if expiry and days_left < 0:
        status = "Expired"

    elif expiry and days_left <= 30:
        status = "Expiring Soon"

    elif medicine.quantity <= 0:
        status = "Out of Stock"

    elif medicine.quantity <= medicine.minimum_stock:
        status = "Low Stock"

    else:
        status = "Healthy"

    return {
        "id": medicine.id,
        "name": medicine.name,
        "batch_number": medicine.batch_number,
        "quantity": medicine.quantity,
        "minimum_stock": medicine.minimum_stock,
        "expiry_date": (
            expiry.isoformat() if expiry else None
        ),
        "pharmacy": (
            medicine.pharmacy.name
            if medicine.pharmacy
            else "My Pharmacy"
        ),
        "pharmacy_id": medicine.pharmacy_id,
        "days_left": days_left,
        "status": status,
    }

# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    return app.send_static_file("index.html")

@app.route("/login")
def login_page():
    return app.send_static_file("login.html")


# --------------------------------------------------
# MEDICINE API
# --------------------------------------------------

@app.route("/api/medicines", methods=["GET"])
def get_medicines():
    medicines = MedicineBatch.query.order_by(
        MedicineBatch.id.desc()
    ).all()

    return jsonify([
        medicine_to_dict(medicine)
        for medicine in medicines
    ])


@app.route("/api/medicines", methods=["POST"])
def add_medicine():
    data = request.get_json(silent=True) or {}

    required_fields = [
        "name",
        "batch_number",
        "quantity",
        "expiry_date",
    ]

    for field in required_fields:
        if not data.get(field):
            return jsonify({
                "error": f"{field} is required"
            }), 400

    try:
        quantity = int(data["quantity"])
        minimum_stock = int(data.get("minimum_stock", 10))

        if quantity < 0 or minimum_stock < 0:
            return jsonify({
                "error": "Quantity cannot be negative"
            }), 400

        expiry_date = date.fromisoformat(
            data["expiry_date"]
        )

    except (ValueError, TypeError):
        return jsonify({
            "error": "Invalid quantity or expiry date"
        }), 400

    pharmacy_name = data.get(
        "pharmacy",
        "My Pharmacy"
    )

    pharmacy = get_or_create_pharmacy(pharmacy_name)

    existing_batch = MedicineBatch.query.filter_by(
        pharmacy_id=pharmacy.id,
        batch_number=data["batch_number"]
    ).first()

    if existing_batch:
        return jsonify({
            "error": "This batch number already exists for this pharmacy"
        }), 409

    medicine = MedicineBatch(
        name=data["name"].strip(),
        batch_number=data["batch_number"].strip(),
        quantity=quantity,
        minimum_stock=minimum_stock,
        expiry_date=expiry_date,
        pharmacy_id=pharmacy.id,
    )

    db.session.add(medicine)
    db.session.commit()

    return jsonify({
        "message": "Medicine added successfully",
        "medicine": medicine_to_dict(medicine),
    }), 201


@app.route("/api/medicines/<int:medicine_id>", methods=["DELETE"])
def delete_medicine(medicine_id):
    medicine = db.session.get(
        MedicineBatch,
        medicine_id
    )

    if not medicine:
        return jsonify({
            "error": "Medicine not found"
        }), 404

    db.session.delete(medicine)
    db.session.commit()

    return jsonify({
        "message": "Medicine deleted successfully"
    })


# --------------------------------------------------
# DASHBOARD API
# --------------------------------------------------


@app.route("/api/dashboard", methods=["GET"])
def dashboard():
    medicines = MedicineBatch.query.all()

    today = date.today()

    total_batches = len(medicines)

    total_units = sum(
        medicine.quantity for medicine in medicines
    )

    low_stock = sum(
        1 for medicine in medicines
        if medicine.quantity <= medicine.minimum_stock
    )

    expired_batches = [
        medicine for medicine in medicines
        if medicine.expiry_date
        and medicine.expiry_date < today
    ]

    high_risk_batches = [
        medicine for medicine in medicines
        if medicine.expiry_date
        and 0 <= (medicine.expiry_date - today).days <= 7
    ]

    expiring_batches = [
        medicine for medicine in medicines
        if medicine.expiry_date
        and 0 <= (medicine.expiry_date - today).days <= 30
    ]

    return jsonify({
        "total_batches": total_batches,
        "total_units": total_units,
        "low_stock": low_stock,

        "expired_batches": len(expired_batches),
        "expired_units": sum(
            medicine.quantity
            for medicine in expired_batches
        ),

        "high_risk_batches": len(high_risk_batches),
        "high_risk_units": sum(
            medicine.quantity
            for medicine in high_risk_batches
        ),

        "expiring_soon": len(expiring_batches),
        "expiring_units": sum(
            medicine.quantity
            for medicine in expiring_batches
        ),
    })


# --------------------------------------------------
# START APPLICATION
# --------------------------------------------------

with app.app_context():
    db.create_all()
    migrate_existing_database()

@app.route("/api/redistribution", methods=["GET"])
def get_redistribution_recommendations():
    from datetime import date, timedelta
    from collections import defaultdict

    batches = MedicineBatch.query.all()

    # Group stock by medicine and pharmacy
    stock = defaultdict(lambda: defaultdict(lambda: {
        "quantity": 0,
        "minimum_stock": 0,
        "pharmacy_name": ""
    }))

    safe_date = date.today() + timedelta(days=7)

    for batch in batches:
        if not batch.pharmacy:
            continue

        if batch.expiry_date <= safe_date:
            continue

        medicine_name = batch.name.strip().lower()
        pharmacy_id = batch.pharmacy_id

        stock[medicine_name][pharmacy_id]["quantity"] += batch.quantity
        stock[medicine_name][pharmacy_id]["minimum_stock"] += batch.minimum_stock
        stock[medicine_name][pharmacy_id]["pharmacy_name"] = (
            batch.pharmacy.name
        )

    recommendations = []

    for medicine_name, pharmacies in stock.items():
        donors = []
        receivers = []

        for pharmacy_id, details in pharmacies.items():
            quantity = details["quantity"]
            minimum = details["minimum_stock"]

            if quantity > minimum:
                donors.append({
                    "pharmacy_id": pharmacy_id,
                    "name": details["pharmacy_name"],
                    "surplus": quantity - minimum
                })

            elif quantity < minimum:
                receivers.append({
                    "pharmacy_id": pharmacy_id,
                    "name": details["pharmacy_name"],
                    "deficit": minimum - quantity
                })

        for donor in donors:
            for receiver in receivers:
                if donor["pharmacy_id"] == receiver["pharmacy_id"]:
                    continue

                transfer_quantity = min(
                    donor["surplus"],
                    receiver["deficit"]
                )

                if transfer_quantity <= 0:
                    continue

                recommendations.append({
                    "medicine": medicine_name.title(),
                    "from_pharmacy": donor["name"],
                    "to_pharmacy": receiver["name"],
                    "recommended_quantity": transfer_quantity,
                    "reason": (
                        f'{donor["name"]} has surplus stock and '
                        f'{receiver["name"]} needs more stock.'
                    )
                })

                donor["surplus"] -= transfer_quantity
                receiver["deficit"] -= transfer_quantity

                if donor["surplus"] <= 0:
                    break

    return jsonify({
        "total_recommendations": len(recommendations),
        "recommendations": recommendations
    })


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
