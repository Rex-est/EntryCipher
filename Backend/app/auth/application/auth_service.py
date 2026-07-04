from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.auth.infrastructure import repository, security
from app.auth.schemas.request import UserCreate, UserLogin
from app.auth.domain.entities import AuthorizedPerson

def register_user(db: Session, user: UserCreate):
    # Regla 1: No correos duplicados
    db_user = repository.get_user_by_email(db, email=user.email)

    if db_user:
        raise HTTPException(status_code=400, detail="El email ya está registrado")
    
    # Regla 2: Validar que el DNI esté en la lista de personas autorizadas
    auth_person = db.query(AuthorizedPerson).filter(AuthorizedPerson.dni == user.dni).first()
    if not auth_person:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Este DNI no está autorizado para registrarse en el sistema."
        )
    
    # Retorno único y limpio
    return repository.create_user(db, user, full_name=auth_person.full_name)


def authenticate_user(db: Session, user: UserLogin):
    db_user = repository.get_user_by_email(db, email=user.email)
    
    # 1. Validar que el usuario exista y la contraseña sea correcta
    if not db_user or not security.verify_password(user.password, db_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Credenciales incorrectas"
        )
    
    # 2. NUEVA VALIDACIÓN: Verificar si el usuario está activo (para usuarios suspendidos)
    if not db_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Usuario suspendido"
        )
    
    # Crear token
    access_token = security.create_access_token(
        data={
            "sub": db_user.email,
            "role": db_user.role.value
        }
    )
    
    from jose import jwt
    decoded = jwt.decode(
        access_token,
        security.SECRET_KEY,
        algorithms=[security.ALGORITHM]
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