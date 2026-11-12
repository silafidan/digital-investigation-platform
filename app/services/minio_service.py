from minio import Minio
from minio.error import S3Error

from app.database import settings


minio_client = Minio(
    endpoint=settings.MINIO_ENDPOINT,
    access_key=settings.MINIO_ACCESS_KEY,
    secret_key=settings.MINIO_SECRET_KEY,
    secure=False,
)


def create_bucket_if_not_exists():
    bucket_name = settings.MINIO_BUCKET_NAME

    if not minio_client.bucket_exists(bucket_name):
        minio_client.make_bucket(bucket_name)

    return bucket_name

def delete_evidence_file(storage_key: str):
    minio_client.remove_object(
        settings.MINIO_BUCKET_NAME,
        storage_key
    )