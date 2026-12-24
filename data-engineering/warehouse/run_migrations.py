"""Idempotent SQL migration runner for SupplyChainIQ PostgreSQL warehouse.

Reads `DATABASE_URL` from environment / `.env`, applies unapplied `*.sql` files
from `database/migrations/` in sorted order, and records each in
`meta.schema_migrations`.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

MIGRATIONS_DIR = Path("database/migrations")


def normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def main() -> None:
    load_dotenv()
    raw_url = os.getenv("DATABASE_URL")
    if not raw_url:
        raise SystemExit("ERROR: DATABASE_URL is not set. Copy .env.example to .env and fill it in.")

    sql_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not sql_files:
        print("No SQL migration files found.")
        return

    engine = create_engine(normalize_database_url(raw_url), pool_pre_ping=True)
    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS meta;"))
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS meta.schema_migrations (
                    migration_name TEXT PRIMARY KEY,
                    applied_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
                """
            )
        )
        applied = {
            row[0]
            for row in conn.execute(text("SELECT migration_name FROM meta.schema_migrations;")).fetchall()
        }

        for sql_file in sql_files:
            if sql_file.name in applied:
                print(f"[SKIP] {sql_file.name} (already applied)")
                continue
            print(f"[APPLY] {sql_file.name} ...")
            sql_content = sql_file.read_text(encoding="utf-8")
            # Call the psycopg3 driver connection directly with no params so literal
            # '%' characters in SQL comments/strings (e.g. "100%-null") are not parsed
            # as format placeholders.
            raw_conn = conn.connection.driver_connection
            assert raw_conn is not None
            raw_conn.execute(sql_content)
            conn.execute(
                text("INSERT INTO meta.schema_migrations (migration_name) VALUES (:name)"),
                {"name": sql_file.name},
            )
            print(f"[OK] {sql_file.name}")

    print("Migrations complete.")


if __name__ == "__main__":
    main()
