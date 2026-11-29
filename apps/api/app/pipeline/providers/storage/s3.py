"""Storage provider factory - supports S3 (MinIO) and local filesystem."""
import boto3
from botocore.config import Config
from app.core.config import settings
from app.pipeline.providers.storage.local import get_local_storage


_s3_client = None
_local_storage = None


def get_s3_client():
    """Get S3 client (MinIO or AWS)."""
    global _s3_client
    if _s3_client is None:
        _s3_client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
            config=Config(signature_version="s3v4"),
        )
    return _s3_client


def get_storage():
    """Get storage backend based on configuration."""
    if settings.effective_storage_backend == "local":
        return get_local_storage()
    return get_s3_client()


def create_bucket_if_not_exists():
    """Create bucket if it doesn't exist."""
    storage = get_storage()
    try:
        if hasattr(storage, 'head_bucket'):
            storage.head_bucket(Bucket=settings.s3_bucket)
        else:
            # Local storage
            storage.create_bucket(settings.s3_bucket)
    except Exception:
        if hasattr(storage, 'create_bucket'):
            storage.create_bucket(settings.s3_bucket, CreateBucketConfiguration={"LocationConstraint": settings.s3_region})
        else:
            # S3 client
            storage.create_bucket(
                Bucket=settings.s3_bucket,
                CreateBucketConfiguration={"LocationConstraint": settings.s3_region},
            )