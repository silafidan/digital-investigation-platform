
import hashlib
import uuid

from fastapi import UploadFile, HTTPException

from app.database import settings
from app.services.minio_service import (
    minio_client,
    create_bucket_if_not_exists,
)


MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
CHUNK_SIZE = 1024 * 1024  # 1 MB


def upload_evidence_file(file: UploadFile):
    # 1. Dosya boyutunu kontrol et
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 50 MB limit."
        )

    # 2. SHA-256 hash hesapla
    sha256 = hashlib.sha256()

    while True:
        chunk = file.file.read(CHUNK_SIZE)

        if not chunk:
            break

        sha256.update(chunk)

    sha256_hash = sha256.hexdigest()

    # 3. Benzersiz storage key oluştur
    storage_key = uuid.uuid4().hex

    # 4. Dosyayı MinIO'ya yükle
    try:
        bucket_name = create_bucket_if_not_exists()

        file.file.seek(0)

        minio_client.put_object(
            bucket_name=bucket_name,
            object_name=storage_key,
            data=file.file,
            length=file_size,
            content_type=file.content_type or "application/octet-stream",
        )

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail="Evidence storage is temporarily unavailable."
        ) from error

    return {
        "file_name": file.filename or "uploaded_file",
        "storage_key": storage_key,
        "content_type": file.content_type or "application/octet-stream",
        "file_size": file_size,
        "sha256_hash": sha256_hash,
    }


def verify_evidence_integrity(storage_key: str, expected_hash: str):
    bucket_name = settings.MINIO_BUCKET_NAME

    response = minio_client.get_object(
        bucket_name,
        storage_key
    )

    sha256 = hashlib.sha256()

    try:
        for chunk in response.stream(CHUNK_SIZE):
            sha256.update(chunk)
    finally:
        response.close()
        response.release_conn()

    actual_hash = sha256.hexdigest()

    return {
        "is_valid": actual_hash == expected_hash,
        "expected_hash": expected_hash,
        "actual_hash": actual_hash,
    }
