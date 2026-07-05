from sqlalchemy import Column, Integer, String, Boolean, Enum
from shared.database.connection import Base
import enum

class RoleEnum(str, enum.Enum):
    USER = "USER"
    OPERATOR = "OPERATOR"
    ADMIN = "ADMIN"

class AuthorizedPerson(Base):
    __tablename__ = "authorized_people"

    dni = Column(String, primary_key=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=True)
    hashed_password = Column(String, nullable=False)
    dni = Column(String, unique=True, index=True, nullable=False)
    role = Column(Enum(RoleEnum), default=RoleEnum.USER)
    is_active = Column(Boolean, default=True)
    last_jti = Column(String, nullable=True) # Para evitar multisesiones
