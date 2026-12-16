
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    ALEMBIC_DATABASE_URL: str | None = None
    JWT_SECRET_KEY: str
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    MINIO_ENDPOINT: str
    MINIO_BUCKET_NAME: str
    MINIO_ACCESS_KEY:str
    MINIO_SECRET_KEY:str

    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()


class Base(DeclarativeBase):
    pass


engine = create_engine(settings.DATABASE_URL)
