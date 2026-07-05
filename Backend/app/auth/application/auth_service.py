from fastapi import HTTPException, status
from jose import jwt
from sqlalchemy.orm import Session

from app.auth.infrastructure import repository, security
from app.auth.schemas.request import UserCreate, UserLogin


def register_user(db: Session, user: UserCreate):
    # 1. Verificar si el email ya existe
    db_user = repository.get_user_by_email(db, email=user.email)

    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El email ya está registrado"
        )

    # 2. Validar que el DNI esté en la lista de personas autorizadas
    from app.auth.domain.entities import AuthorizedPerson

    auth_person = (
        db.query(AuthorizedPerson)
        .filter(AuthorizedPerson.dni == user.dni)
        .first()
    )

    if not auth_person:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Este DNI no está autorizado para registrarse en el sistema."
        )

    # 3. Crear el usuario usando la información de la lista blanca
    return repository.create_user(
        db,
        user,
        full_name=auth_person.full_name
    )


def authenticate_user(db: Session, user: UserLogin):
    # 1. Buscar usuario y validar contraseña
    db_user = repository.get_user_by_email(db, email=user.email)

    if (
        not db_user
        or not security.verify_password(
            user.password,
            db_user.hashed_password
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas"
        )

    # 2. Verificar si el usuario está activo
    if not db_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Esta cuenta ha sido suspendida. "
                "Por favor, contacte al administrador."
            )
        )

    # 3. Generar token de acceso
    access_token = security.create_access_token(
        data={
            "sub": db_user.email,
            "role": db_user.role.value
        }
    )

    # 4. Gestión de sesión: extraer el JTI del token emitido
    decoded = jwt.decode(
        access_token,
        security.SECRET_KEY,
        algorithms=[security.ALGORITHM],
        audience=security.JWT_AUDIENCE,
        issuer=security.JWT_ISSUER,
        options={
            "require_aud": True,
            "require_iss": True
        }
    )

    db_user.last_jti = decoded.get("jti")
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": db_user.role.value
    }