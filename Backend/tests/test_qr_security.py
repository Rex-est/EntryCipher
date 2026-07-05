import time
from datetime import datetime

import pytest
from fastapi import HTTPException

from app.auth.application import auth_service
from app.auth.domain.entities import AuthorizedPerson
from app.auth.schemas.request import UserCreate
from app.events.infrastructure import repository as event_repo
from app.events.schemas.request import (
    EventCreate,
    EventZoneCreate,
    PricingTierCreate
)
from app.tickets.application import ticket_service


def _create_ticket_for_qr_security(db, email: str, dni: str):
    authorized_person = AuthorizedPerson(
        dni=dni,
        full_name=f"Usuario QR de prueba {dni}"
    )

    db.add(authorized_person)
    db.commit()

    user = auth_service.register_user(
        db,
        UserCreate(
            email=email,
            password="pwd",
            dni=dni
        )
    )

    event_data = EventCreate(
        name="QR Security Event",
        location="Local",
        date=datetime.utcnow(),
        zones=[
            EventZoneCreate(
                name="General",
                total_capacity=10,
                is_numbered=False,
                tiers=[
                    PricingTierCreate(
                        name="General",
                        price=25.0,
                        stock_limit=10
                    )
                ]
            )
        ]
    )

    event = event_repo.create_event(db, event_data)

    ticket = ticket_service.buy_ticket(
        db,
        event.id,
        user.id,
        event.zones[0].id
    )

    return user, ticket


def test_dynamic_qr_rejects_invalid_token(db):
    user, ticket = _create_ticket_for_qr_security(
        db,
        "invalid-qr@test.com",
        "555111"
    )

    qr_data = ticket_service.get_dynamic_qr_token(
        db,
        ticket.ticket_code,
        user.id
    )

    invalid_token = (
        "000000"
        if qr_data["dynamic_token"] != "000000"
        else "111111"
    )

    with pytest.raises(HTTPException) as exc:
        ticket_service.validate_dynamic_ticket(
            db,
            ticket.ticket_code,
            invalid_token
        )

    assert exc.value.status_code == 401

    db.refresh(ticket)
    assert ticket.is_used is False


def test_dynamic_qr_rejects_expired_token(db):
    user, ticket = _create_ticket_for_qr_security(
        db,
        "expired-qr@test.com",
        "555222"
    )

    totp = ticket_service._get_ticket_totp(ticket)
    current_token = totp.now()
    expired_token = None

    for steps_back in range(2, 10):
        candidate = totp.at(
            int(time.time())
            - ticket_service.QR_TOKEN_INTERVAL_SECONDS * steps_back
        )

        if candidate != current_token:
            expired_token = candidate
            break

    assert expired_token is not None

    with pytest.raises(HTTPException) as exc:
        ticket_service.validate_dynamic_ticket(
            db,
            ticket.ticket_code,
            expired_token
        )

    assert exc.value.status_code == 401

    db.refresh(ticket)
    assert ticket.is_used is False


def test_dynamic_qr_can_only_be_used_once(db):
    user, ticket = _create_ticket_for_qr_security(
        db,
        "single-use-qr@test.com",
        "555333"
    )

    qr_data = ticket_service.get_dynamic_qr_token(
        db,
        ticket.ticket_code,
        user.id
    )

    ticket_code, dynamic_token = qr_data["qr_payload"].split("|", 1)

    response = ticket_service.validate_dynamic_ticket(
        db,
        ticket_code,
        dynamic_token
    )

    assert response["status"] == "SUCCESS"
    assert "user" not in response
    assert response["ticket"]["event"] == "QR Security Event"

    with pytest.raises(HTTPException) as exc:
        ticket_service.validate_dynamic_ticket(
            db,
            ticket_code,
            dynamic_token
        )

    assert exc.value.status_code == 409


def test_used_ticket_cannot_generate_another_qr(db):
    user, ticket = _create_ticket_for_qr_security(
        db,
        "used-ticket@test.com",
        "555444"
    )

    qr_data = ticket_service.get_dynamic_qr_token(
        db,
        ticket.ticket_code,
        user.id
    )

    ticket_code, dynamic_token = qr_data["qr_payload"].split("|", 1)

    ticket_service.validate_dynamic_ticket(
        db,
        ticket_code,
        dynamic_token
    )

    with pytest.raises(HTTPException) as exc:
        ticket_service.get_dynamic_qr_token(
            db,
            ticket.ticket_code,
            user.id
        )

    assert exc.value.status_code == 409