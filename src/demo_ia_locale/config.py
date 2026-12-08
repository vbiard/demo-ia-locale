import os
from pathlib import Path

from dotenv import load_dotenv
from psycopg.conninfo import make_conninfo

PROJECT_DIR = Path(__file__).resolve().parents[2]

# Containers get their settings from Compose; on the host, from .env.
load_dotenv(PROJECT_DIR / ".env")

READER_ROLE = "cafe_reader"


def cafe_conninfo(user: str, password: str) -> str:
    """Connection string to the database of the Données demo."""
    return make_conninfo(
        host=os.environ.get("CAFE_DB_HOST", "localhost"),
        port=os.environ.get("CAFE_DB_PORT", "5432"),
        dbname=os.environ.get("CAFE_DB_NAME", "cafe_sales"),
        user=user,
        password=password,
        application_name="demo-ia-locale",
    )


def reader_conninfo() -> str:
    """Connection of the SQL tools, with the read-only role."""
    return cafe_conninfo(READER_ROLE, os.environ["CAFE_DB_READER_PASSWORD"])


def admin_conninfo() -> str:
    """Connection with the owner of the database, to create the read-only role."""
    return cafe_conninfo(os.environ["CAFE_DB_ADMIN_USER"], os.environ["CAFE_DB_ADMIN_PASSWORD"])
