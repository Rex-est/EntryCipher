import pytest
from fastapi import HTTPException

from app.admin.presentation.routes import toggle_user_status
from app.auth.application import auth_service
from app.auth.domain.entities import AuthorizedPerson, RoleEnum
from app.auth.schemas.request import UserCreate


def _create_user(db, email: str, dni: str, role: RoleEnum):
    authorized_person = AuthorizedPerson(
        dni=dni,
        full_name=f"Usuario de prueba {dni}"
    )

    db.add(authorized_person)
    db.commit()

    user = auth_service.register_user(
        db,
        UserCreate(
            email=email,
            password="password123",
            dni=dni
        )
    )

    user.role = role
    db.commit()
    db.refresh(user)

    return user


def test_admin_cannot_suspend_self(db):
    admin = _create_user(
        db,
        "admin-self@test.com",
        "900001",
        RoleEnum.ADMIN
    )

    with pytest.raises(HTTPException) as exc:
        toggle_user_status(
            user_id=admin.id,
            db=db,
            admin_user=admin
        )

    assert exc.value.status_code == 403

    db.refresh(admin)
    assert admin.is_active is True


def test_admin_cannot_suspend_another_admin(db):
    admin = _create_user(
        db,
        "admin-one@test.com",
        "900002",
        RoleEnum.ADMIN
    )

    target_admin = _create_user(
        db,
        "admin-two@test.com",
        "900003",
        RoleEnum.ADMIN
    )

    with pytest.raises(HTTPException) as exc:
        toggle_user_status(
            user_id=target_admin.id,
            db=db,
            admin_user=admin
        )

    assert exc.value.status_code == 403

    db.refresh(target_admin)
    assert target_admin.is_active is True


def test_admin_cannot_suspend_operator(db):
    admin = _create_user(
        db,
        "admin-operator@test.com",
        "900004",
        RoleEnum.ADMIN
    )

    operator = _create_user(
        db,
        "operator@test.com",
        "900005",
        RoleEnum.OPERATOR
    )

    with pytest.raises(HTTPException) as exc:
        toggle_user_status(
            user_id=operator.id,
            db=db,
            admin_user=admin
        )

    assert exc.value.status_code == 403

    db.refresh(operator)
    assert operator.is_active is True


def test_admin_can_suspend_buyer_and_revoke_session(db):
    admin = _create_user(
        db,
        "admin-buyer@test.com",
        "900006",
        RoleEnum.ADMIN
    )

    buyer = _create_user(
        db,
        "buyer@test.com",
        "900007",
        RoleEnum.USER
    )

    buyer.last_jti = "active-session-jti"
    db.commit()

    response = toggle_user_status(
        user_id=buyer.id,
        db=db,
        admin_user=admin
    )

    assert response["is_active"] is False

    db.refresh(buyer)
    assert buyer.is_active is False
    assert buyer.last_jti is None