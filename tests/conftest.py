
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.database import Base
from app.main import app
from app.models.user import User
from app.dependencies import get_db


# Testler için bellekte çalışan ayrı bir SQLite veritabanı
TEST_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


@pytest.fixture()
def client():
    # Test öncesinde tablolar oluşturulur
    Base.metadata.create_all(bind=test_engine)

    # API'nin test veritabanını kullanması sağlanır
    def override_get_db():
        with TestingSessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture()
def test_user(client):
    # Test veritabanında örnek kullanıcı oluşturulur
    with TestingSessionLocal() as session:
        user = User(
            email="test@example.com",
            password_hash=hash_password("Test123!"),
            role="investigator",
        )

        session.add(user)
        session.commit()
        session.refresh(user)

        yield user
@pytest.fixture()
def db_session(client):
    with TestingSessionLocal() as session:
        yield session