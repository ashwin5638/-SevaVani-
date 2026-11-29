"""Local filesystem storage provider for development without MinIO."""
import os
import shutil
from pathlib import Path
from app.core.config import settings


class LocalStorage:
    def __init__(self):
        self.base_path = Path(settings.local_storage_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def put_object(self, Bucket: str, Key: str, Body: bytes, ContentType: str = None):
        """Store object in local filesystem."""
        file_path = self.base_path / Bucket / Key
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(Body)
        return {"ETag": f'"{hash(Body)}"'}

    def get_object(self, Bucket: str, Key: str):
        """Retrieve object from local filesystem."""
        file_path = self.base_path / Bucket / Key
        if not file_path.exists():
            raise FileNotFoundError(f"Object not found: {Bucket}/{Key}")
        return {"Body": file_path.read_bytes()}

    def head_object(self, Bucket: str, Key: str):
        """Check if object exists."""
        file_path = self.base_path / Bucket / Key
        if not file_path.exists():
            raise FileNotFoundError(f"Object not found: {Bucket}/{Key}")
        stat = file_path.stat()
        return {"ContentLength": stat.st_size, "ETag": f'"{stat.st_mtime}"'}

    def delete_object(self, Bucket: str, Key: str):
        """Delete object from local filesystem."""
        file_path = self.base_path / Bucket / Key
        if file_path.exists():
            file_path.unlink()
        return {}

    def list_objects(self, Bucket: str, Prefix: str = ""):
        """List objects in bucket."""
        bucket_path = self.base_path / Bucket
        if not bucket_path.exists():
            return {"Contents": []}
        
        prefix_path = bucket_path / Prefix if Prefix else bucket_path
        if not prefix_path.exists():
            return {"Contents": []}
            
        objects = []
        if prefix_path.is_file():
            stat = prefix_path.stat()
            objects.append({"Key": str(prefix_path.relative_to(self.base_path / Bucket)), "Size": stat.st_size})
        else:
            for file_path in prefix_path.rglob("*"):
                if file_path.is_file():
                    stat = file_path.stat()
                    objects.append({"Key": str(file_path.relative_to(self.base_path / Bucket)), "Size": stat.st_size})
        return {"Contents": objects}

    def create_bucket(self, Bucket: str, CreateBucketConfiguration: dict = None):
        """Create bucket (directory)."""
        bucket_path = self.base_path / Bucket
        bucket_path.mkdir(parents=True, exist_ok=True)
        return {}


_local_storage = None


def get_local_storage() -> LocalStorage:
    global _local_storage
    if _local_storage is None:
        _local_storage = LocalStorage()
    return _local_storage