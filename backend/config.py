
import os


class Config:
    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "medsupply-development-key"
    )

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///medsupply.db"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
