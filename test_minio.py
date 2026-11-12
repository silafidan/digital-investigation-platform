from app.services.minio_service import (
    minio_client,
    create_bucket_if_not_exists,
)

bucket_name = create_bucket_if_not_exists()

print("MinIO bağlantısı başarılı!")
print("Bucket:", bucket_name)
print("Bucket mevcut:", minio_client.bucket_exists(bucket_name))
