"""Create or update the read-only role of the SQL tools (reader-setup).

Idempotent: run it after each data reload of the Données demo, which
recreates the tables and so removes the privileges of the role.
"""

import os

import psycopg
from psycopg import sql

from demo_ia_locale.config import PROJECT_DIR, READER_ROLE, admin_conninfo

PRIVILEGES_FILE = PROJECT_DIR / "db" / "reader.sql"


def main() -> None:
    password = os.environ["CAFE_DB_READER_PASSWORD"]
    with psycopg.connect(admin_conninfo(), autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_roles WHERE rolname = %s", (READER_ROLE,)
        ).fetchone()
        verb = "ALTER" if exists else "CREATE"
        conn.execute(
            sql.SQL("{} ROLE {} LOGIN PASSWORD {}").format(
                sql.SQL(verb), sql.Identifier(READER_ROLE), sql.Literal(password)
            )
        )
        conn.execute(PRIVILEGES_FILE.read_text())
    print(f"Role {READER_ROLE} {'updated' if exists else 'created'}, read-only privileges granted.")
