from datetime import datetime, timedelta

import pytest
from fastapi import HTTPException

from app.auth.application import auth_service
from app.auth.schemas.request import UserCreate
from app.events.infrastructure import repository as event_repo
from app.events.schemas.request import (
    EventCreate,
    EventZoneCreate,
    PricingTierCreate,
)
from app.payments.application import payment_service
from app.payments.domain.entities import PaymentStatus
from app.tickets.domain.entities import Ticket


def create_payment_user(db, email: str, dni: str):
    return auth_service.register_user(
        db,
        UserCreate(
            email=email,
            password="pwd",
            dni=dni
        )
    )


def create_payment_event(db):
    event_data = EventCreate(
        name="SafeTicket Pay Confirmation Demo",
        location="Lima",
        date=datetime.utcnow(),
        zones=[
            EventZoneCreate(
                name="VIP",
                total_capacity=10,
                is_numbered=False,
                tiers=[
                    PricingTierCreate(
                        name="Early Bird",
                        price=75.0,
                        stock_limit=5
                    )
                ]
            )
        ]
    )

    return event_repo.create_event(db, event_data)


def test_confirmations_issue_exactly_one_ticket(db):
    user = create_payment_user(
        db,
        "lifecycle@test.com",
        "111222"
    )
    event = create_payment_event(db)
    zone = event.zones[0]

    payment = payment_service.create_payment_intent(
        db,
        event.id,
        user.id,
        zone.id
    )

    detected = payment_service.simulate_payment_detection(
        db,
        payment.reference
    )

    assert detected.status == PaymentStatus.PAYMENT_DETECTED
    assert detected.transaction_hash.startswith("DEMO-ECP-")

    first_confirmation = payment_service.advance_payment_confirmation(
        db,
        payment.reference
    )

    assert first_confirmation.status == PaymentStatus.CONFIRMING
    assert first_confirmation.confirmations == 1
    assert first_confirmation.ticket_id is None

    second_confirmation = payment_service.advance_payment_confirmation(
        db,
        payment.reference
    )

    assert second_confirmation.status == PaymentStatus.CONFIRMING
    assert second_confirmation.confirmations == 2

    completed_payment = payment_service.advance_payment_confirmation(
        db,
        payment.reference
    )

    assert completed_payment.status == PaymentStatus.TICKET_ISSUED
    assert completed_payment.confirmations == 3
    assert completed_payment.ticket_id is not None

    tickets = db.query(Ticket).filter(
        Ticket.user_id == user.id,
        Ticket.event_id == event.id
    ).all()

    assert len(tickets) == 1
    assert tickets[0].id == completed_payment.ticket_id
    assert tickets[0].price_paid == 75.0


def test_repeated_confirmation_does_not_issue_second_ticket(db):
    user = create_payment_user(
        db,
        "idempotent@test.com",
        "333"
    )
    event = create_payment_event(db)
    zone = event.zones[0]

    payment = payment_service.create_payment_intent(
        db,
        event.id,
        user.id,
        zone.id
    )

    payment_service.simulate_payment_detection(
        db,
        payment.reference
    )

    for _ in range(3):
        completed_payment = payment_service.advance_payment_confirmation(
            db,
            payment.reference
        )

    repeated_result = payment_service.advance_payment_confirmation(
        db,
        payment.reference
    )

    tickets = db.query(Ticket).filter(
        Ticket.user_id == user.id,
        Ticket.event_id == event.id
    ).all()

    assert repeated_result.status == PaymentStatus.TICKET_ISSUED
    assert repeated_result.ticket_id == completed_payment.ticket_id
    assert len(tickets) == 1


def test_expired_payment_cannot_be_detected(db):
    user = create_payment_user(
        db,
        "expired-payment@test.com",
        "444"
    )
    event = create_payment_event(db)
    zone = event.zones[0]

    payment = payment_service.create_payment_intent(
        db,
        event.id,
        user.id,
        zone.id
    )

    payment.expires_at = datetime.utcnow() - timedelta(seconds=1)
    db.commit()

    with pytest.raises(HTTPException) as exc:
        payment_service.simulate_payment_detection(
            db,
            payment.reference
        )

    assert exc.value.status_code == 409

    db.refresh(payment)
    assert payment.status == PaymentStatus.EXPIRED