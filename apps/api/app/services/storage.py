"""Object storage abstraction — MinIO (dev) and AWS S3 (prod)."""
from __future__ import annotations

import io
from abc import ABC, abstractmethod
from functools import lru_cache

from app.core.config import settings


class StorageService(ABC):
    @abstractmethod
    async def upload(self, key: str, data: io.BytesIO, content_type: str = "application/octet-stream") -> str:
        ...

    @abstractmethod
    async def download(self, key: str) -> bytes:
        ...

    @abstractmethod
    async def get_presigned_url(self, key: str, expires_in: int = 3600) -> str:
        ...

    @abstractmethod
    async def delete(self, key: str) -> None:
        ...


class MinIOStorage(StorageService):
    def __init__(self):
        from minio import Minio
        from minio.error import S3Error

        self.client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        self.bucket = settings.MINIO_BUCKET
        self._ensure_bucket()

    def _ensure_bucket(self):
        from minio.error import S3Error
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
        except Exception:
            pass  # bucket may already exist or not reachable at startup

    async def upload(self, key: str, data: io.BytesIO, content_type: str = "application/octet-stream") -> str:
        import asyncio
        raw = data.read()
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: self.client.put_object(
                self.bucket, key, io.BytesIO(raw), len(raw), content_type=content_type
            ),
        )
        return key

    async def download(self, key: str) -> bytes:
        import asyncio
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None, lambda: self.client.get_object(self.bucket, key)
        )
        return response.read()

    async def get_presigned_url(self, key: str, expires_in: int = 3600) -> str:
        import asyncio
        from datetime import timedelta
        loop = asyncio.get_event_loop()
        url = await loop.run_in_executor(
            None,
            lambda: self.client.presigned_get_object(self.bucket, key, expires=timedelta(seconds=expires_in)),
        )
        return url

    async def delete(self, key: str) -> None:
        import asyncio
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: self.client.remove_object(self.bucket, key))


class AWSS3Storage(StorageService):
    def __init__(self):
        import boto3
        self.client = boto3.client(
            "s3",
            region_name=settings.AWS_REGION,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        )
        self.bucket = settings.AWS_S3_BUCKET

    async def upload(self, key: str, data: io.BytesIO, content_type: str = "application/octet-stream") -> str:
        import asyncio
        loop = asyncio.get_event_loop()
        raw = data.read()
        await loop.run_in_executor(
            None,
            lambda: self.client.put_object(
                Bucket=self.bucket, Key=key, Body=raw, ContentType=content_type
            ),
        )
        return key

    async def download(self, key: str) -> bytes:
        import asyncio
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None, lambda: self.client.get_object(Bucket=self.bucket, Key=key)
        )
        return response["Body"].read()

    async def get_presigned_url(self, key: str, expires_in: int = 3600) -> str:
        import asyncio
        loop = asyncio.get_event_loop()
        url = await loop.run_in_executor(
            None,
            lambda: self.client.generate_presigned_url(
                "get_object", Params={"Bucket": self.bucket, "Key": key}, ExpiresIn=expires_in
            ),
        )
        return url

    async def delete(self, key: str) -> None:
        import asyncio
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: self.client.delete_object(Bucket=self.bucket, Key=key))


@lru_cache()
def get_storage_service() -> StorageService:
    if settings.STORAGE_PROVIDER == "s3":
        return AWSS3Storage()
    return MinIOStorage()
