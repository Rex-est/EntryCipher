import os

# Configuración aislada y determinista para pruebas.
# No utiliza credenciales ni estados del entorno local.
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["JWT_SECRET_KEY"] = (
    "test-secret-key-only-for-automated-tests-1234567890"
)
os.environ["JWT_ALGORITHM"] = "HS256"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "15"
os.environ["APP_ENVIRONMENT"] = "test"
os.environ["PAYMENTS_DEMO_MODE"] = "true"

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.auth.domain.entities import AuthorizedPerson
from main import app
from shared.database.connection import Base, get_db


SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


@pytest.fixture(scope="function")
def db():
    Base.metadata.create_all(bind=engine)
    database_session = TestingSessionLocal()

    authorized_list = [
        ("12345678X", "Test User"),
        ("87654321X", "Suspended User"),
        ("87654322X", "Token User"),
        ("87654323X", "Session User"),
        ("99999990X", "Rate User 0"),
        ("99999991X", "Rate User 1"),
        ("99999992X", "Rate User 2"),
        ("99999993X", "Rate User 3"),
        ("99999994X", "Rate User 4"),
        ("111222", "Buyer User"),
        ("333", "Soldout User"),
        ("444", "User 444")
    ]

    for dni, name in authorized_list:
        database_session.add(
            AuthorizedPerson(dni=dni, full_name=name)
        )

    database_session.commit()

    try:
        yield database_session
    finally:
        database_session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db):
    from fastapi.testclient import TestClient

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()