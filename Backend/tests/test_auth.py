import time

import pytest
from fastapi import HTTPException
from jose import jwt

from app.auth.application import auth_service
from app.auth.domain.entities import User
from app.auth.infrastructure import security
from app.auth.schemas.request import UserCreate, UserLogin
from shared.security.dependencies import get_current_user


def decode_test_token(token: str):
    return jwt.decode(
        token,
        security.SECRET_KEY,
        algorithms=[security.ALGORITHM],
        audience=security.JWT_AUDIENCE,
        issuer=security.JWT_ISSUER,
        options={
            "require_aud": True,
            "require_iss": True
        }
    )


def _register_and_login_user(db, email: str, dni: str):
    user_data = UserCreate(
        email=email,
        password="password123",
        dni=dni
    )
    auth_service.register_user(db, user_data)

    login_data = UserLogin(
        email=email,
        password="password123"
    )

    return auth_service.authenticate_user(db, login_data)


def test_anti_multisession_logic(db):
    user_data = UserCreate(
        email="test@example.com",
        password="password123",
        dni="12345678X"
    )
    auth_service.register_user(db, user_data)

    login_data = UserLogin(
        email="test@example.com",
        password="password123"
    )

    res1 = auth_service.authenticate_user(db, login_data)
    token1 = res1["access_token"]

    decoded1 = decode_test_token(token1)
    jti1 = decoded1.get("jti")

    user = db.query(User).filter(User.email == "test@example.com").first()
    assert user.last_jti == jti1

    res2 = auth_service.authenticate_user(db, login_data)
    token2 = res2["access_token"]

    decoded2 = decode_test_token(token2)
    jti2 = decoded2.get("jti")

    assert jti1 != jti2

    db.refresh(user)
    assert user.last_jti == jti2
    assert user.last_jti != jti1


def test_invalid_credentials(db):
    login_data = UserLogin(
        email="no@existe.com",
        password="password"
    )

    with pytest.raises(HTTPException) as exc:
        auth_service.authenticate_user(db, login_data)

    assert exc.value.status_code == 401


def test_access_token_uses_fifteen_minute_expiration():
    token = security.create_access_token({"sub": "expiration-test"})
    decoded = decode_test_token(token)

    remaining_seconds = decoded["exp"] - time.time()

    assert security.ACCESS_TOKEN_EXPIRE_MINUTES == 15
    assert remaining_seconds <= 15 * 60
    assert remaining_seconds > 14 * 60


def test_access_token_contains_expected_issuer_and_audience():
    token = security.create_access_token({"sub": "claims-test"})
    decoded = decode_test_token(token)

    assert decoded["iss"] == security.JWT_ISSUER
    assert decoded["aud"] == security.JWT_AUDIENCE


def test_suspended_user_cannot_login(db):
    user_data = UserCreate(
        email="suspended-login@test.com",
        password="password123",
        dni="87654321X"
    )
    auth_service.register_user(db, user_data)

    db_user = db.query(User).filter(
        User.email == "suspended-login@test.com"
    ).first()

    db_user.is_active = False
    db.commit()

    login_data = UserLogin(
        email="suspended-login@test.com",
        password="password123"
    )

    with pytest.raises(HTTPException) as exc:
        auth_service.authenticate_user(db, login_data)

    assert exc.value.status_code == 403


def test_suspended_user_cannot_use_existing_token(db):
    user_data = UserCreate(
        email="suspended-token@test.com",
        password="password123",
        dni="87654322X"
    )
    auth_service.register_user(db, user_data)

    login_data = UserLogin(
        email="suspended-token@test.com",
        password="password123"
    )
    login_response = auth_service.authenticate_user(db, login_data)

    db_user = db.query(User).filter(
        User.email == "suspended-token@test.com"
    ).first()

    db_user.is_active = False
    db.commit()

    with pytest.raises(HTTPException) as exc:
        get_current_user(
            token=login_response["access_token"],
            db=db
        )

    assert exc.value.status_code == 401


def test_previous_session_token_is_rejected(db):
    user_data = UserCreate(
        email="session-replaced@test.com",
        password="password123",
        dni="87654323X"
    )
    auth_service.register_user(db, user_data)

    login_data = UserLogin(
        email="session-replaced@test.com",
        password="password123"
    )

    first_login = auth_service.authenticate_user(db, login_data)
    second_login = auth_service.authenticate_user(db, login_data)

    with pytest.raises(HTTPException) as exc:
        get_current_user(
            token=first_login["access_token"],
            db=db
        )

    assert exc.value.status_code == 401

    current_user = get_current_user(
        token=second_login["access_token"],
        db=db
    )

    assert current_user.email == "session-replaced@test.com"


def test_token_with_invalid_issuer_is_rejected(db):
    login_response = _register_and_login_user(
        db,
        "invalid-issuer@test.com",
        "12345678X"
    )

    claims = decode_test_token(login_response["access_token"])
    claims["iss"] = "untrusted-api"

    invalid_token = jwt.encode(
        claims,
        security.SECRET_KEY,
        algorithm=security.ALGORITHM
    )

    with pytest.raises(HTTPException) as exc:
        get_current_user(token=invalid_token, db=db)

    assert exc.value.status_code == 401


def test_token_with_invalid_audience_is_rejected(db):
    login_response = _register_and_login_user(
        db,
        "invalid-audience@test.com",
        "12345678X"
    )

    claims = decode_test_token(login_response["access_token"])
    claims["aud"] = "untrusted-frontend"

    invalid_token = jwt.encode(
        claims,
        security.SECRET_KEY,
        algorithm=security.ALGORITHM
    )

    with pytest.raises(HTTPException) as exc:
        get_current_user(token=invalid_token, db=db)

    assert exc.value.status_code == 401


def test_token_without_subject_is_rejected(db):
    login_response = _register_and_login_user(
        db,
        "missing-sub@test.com",
        "12345678X"
    )

    claims = decode_test_token(login_response["access_token"])
    claims.pop("sub")

    invalid_token = jwt.encode(
        claims,
        security.SECRET_KEY,
        algorithm=security.ALGORITHM
    )

    with pytest.raises(HTTPException) as exc:
        get_current_user(token=invalid_token, db=db)

    assert exc.value.status_code == 401


def test_token_without_jti_is_rejected(db):
    login_response = _register_and_login_user(
        db,
        "missing-jti@test.com",
        "12345678X"
    )

    claims = decode_test_token(login_response["access_token"])
    claims.pop("jti")

    invalid_token = jwt.encode(
        claims,
        security.SECRET_KEY,
        algorithm=security.ALGORITHM
    )

    with pytest.raises(HTTPException) as exc:
        get_current_user(token=invalid_token, db=db)

    assert exc.value.status_code == 401


def test_create_access_token_claims():
    claims = {"sub": "test", "custom": "claim"}
    token = security.create_access_token(claims)
    decoded = decode_test_token(token)

    assert decoded["sub"] == "test"
    assert decoded["custom"] == "claim"


def test_register_duplicate_email(db):
    user_data = UserCreate(
        email="dup@example.com",
        password="password123",
        dni="12345678X"
    )
    auth_service.register_user(db, user_data)

    with pytest.raises(HTTPException) as exc:
        auth_service.register_user(db, user_data)

    assert exc.value.status_code == 400
    assert "email ya est" in exc.value.detail


def test_authenticate_user_non_existent_email(db):
    login_data = UserLogin(
        email="notfound@example.com",
        password="password123"
    )

    with pytest.raises(HTTPException) as exc:
        auth_service.authenticate_user(db, login_data)

    assert exc.value.status_code == 401