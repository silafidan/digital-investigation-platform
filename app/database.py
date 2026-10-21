from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET_KEY:str
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = {
        "env_file": ".env"
    }


settings = Settings()

class Base(DeclarativeBase):
    pass

#create_engine() → SQLAlchemy'nin PostgreSQL ile konuşmak için kullanacağı bağlantı motorunu oluşturur.
engine = create_engine(settings.DATABASE_URL)
#engine → ileride modellerimizin/veritabanı işlemlerimizin üzerinden çalışacağı temel bağlantı noktası.


