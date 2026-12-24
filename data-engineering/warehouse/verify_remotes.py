"""Smoke test for remote persistence (Neon PostgreSQL + Cloudflare R2).

Never prints credentials or secret values.
"""

from __future__ import annotations

import os

import boto3
from botocore.client import Config
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


def normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def check_postgres() -> bool:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        print("[SKIP] PostgreSQL: DATABASE_URL not set in .env")
        return False
    try:
        engine = create_engine(normalize_database_url(db_url), pool_pre_ping=True)
        with engine.connect() as conn:
            ver = conn.execute(text("SELECT version();")).scalar()
            print(f"[OK] PostgreSQL connected: {str(ver).split(',')[0]}")
            return True
    except Exception as exc:
        print(f"[FAIL] PostgreSQL connection failed: {type(exc).__name__}")
        return False


def check_r2() -> bool:
    endpoint = os.getenv("OBJECT_STORAGE_ENDPOINT_URL")
    bucket = os.getenv("OBJECT_STORAGE_BUCKET")
    access_key = os.getenv("OBJECT_STORAGE_ACCESS_KEY_ID")
    secret_key = os.getenv("OBJECT_STORAGE_SECRET_ACCESS_KEY")
    region = os.getenv("OBJECT_STORAGE_REGION", "auto")

    if not all([endpoint, bucket, access_key, secret_key]):
        print("[SKIP] Object storage: one or more OBJECT_STORAGE_* vars not set in .env")
        return False
    try:
        s3 = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
            config=Config(signature_version="s3v4"),
        )
        s3.head_bucket(Bucket=bucket)
        print(f"[OK] Object storage bucket accessible: {bucket}")
        return True
    except Exception as exc:
        print(f"[FAIL] Object storage check failed: {type(exc).__name__}")
        return False


def main() -> None:
    load_dotenv()
    pg_ok = check_postgres()
    r2_ok = check_r2()
    if pg_ok and r2_ok:
        print("\nAll remote services verified!")
    else:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
