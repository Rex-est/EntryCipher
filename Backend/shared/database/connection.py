import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings


os.environ["PGCLIENTENCODING"] = "utf-8"

# Por ahora usaremos una cadena de conexión local genérica
SQLALCHEMY_DATABASE_URL = "postgresql://postgres:Gappi532915@localhost:5432/entrycipher"

engine = create_engine(SQLALCHEMY_DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()