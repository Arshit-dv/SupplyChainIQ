"""S3-compatible object storage helper (Cloudflare R2)."""

from __future__ import annotations

from typing import Any

import boto3
from botocore.client import Config

from app.core.config import get_settings


def get_s3_client() -> Any:
    settings = get_settings()
    if not settings.storage_configured:
        raise RuntimeError("Object storage environment variables are not fully configured.")
    return boto3.client(
        "s3",
        endpoint_url=settings.object_storage_endpoint_url,
        aws_access_key_id=settings.object_storage_access_key_id,
        aws_secret_access_key=settings.object_storage_secret_access_key,
        region_name=settings.object_storage_region,
        config=Config(signature_version="s3v4"),
    )


def check_storage_connection() -> tuple[bool, str]:
    """Verify bucket accessibility via HeadBucket without exposing credentials."""
    settings = get_settings()
    if not settings.storage_configured:
        return False, "not_configured"
    try:
        client = get_s3_client()
        client.head_bucket(Bucket=settings.object_storage_bucket)
        return True, "ok"
    except Exception:
        return False, "unreachable"
