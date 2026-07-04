import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-secret-key-only-for-automated-tests-1234567890"
)
os.environ.setdefault("JWT_ALGORITHM", "HS256")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "15")

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from shared.database.connection import Base, get_db
from main import app
from app.auth.domain.entities import AuthorizedPerson 


# Base de datos SQLite para pruebas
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
    # 1. Crear tablas
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    # 2. Precargar DNIs necesarios para que los tests pasen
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
        person = AuthorizedPerson(dni=dni, full_name=name)
        db.add(person)
    db.commit()
    
    try:
        yield db
    finally:
        db.close()
        # 3. Limpiar tablas
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db):
    from fastapi.testclient import TestClient
    
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:
        yield c # CORRECCIÓN: Aquí tenías 'client' (variable no definida), debe ser 'c'
    app.dependency_overrides.clear()
