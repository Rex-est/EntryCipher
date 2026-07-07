from datetime import datetime
from decimal import Decimal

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


def create_payment_user(db, email: str, dni: str):
    return auth_service.register_user(
        db,
        UserCreate(
            email=email,
            password="pwd",
            dni=dni
        )
    )


def create_payment_event(
    db,
    max_tickets_per_user: int = 4,
    tiers: list[PricingTierCreate] | None = None
):
    event_data = EventCreate(
        name="SafeTicket Crypto Demo",
        location="Lima",
        date=datetime.utcnow(),
        max_tickets_per_user=max_tickets_per_user,
        zones=[
            EventZoneCreate(
                name="VIP",
                total_capacity=10,
                is_numbered=False,
                tiers=tiers or [
                    PricingTierCreate(
                        name="Early Bird",
                        price=75.0,
                        stock_limit=2
                    )
                ]
            )
        ]
    )

    return event_repo.create_event(db, event_data)


def test_payment_intent_locks_price_and_calculates_usdt(db):
    user = create_payment_user(
        db,
        "payment@test.com",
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

    assert payment.reference.startswith("ECP-")
    assert payment.status == PaymentStatus.PENDING
    assert payment.amount_pen == Decimal("75.00")
    assert payment.exchange_rate == Decimal("3.7500")
    assert payment.amount_usdt == Decimal("20.000000")
    assert payment.confirmations == 0
    assert payment.confirmations_required == 3
    assert payment.payment_address == (
        f"sandbox://safeticket-pay/{payment.reference}"
    )
    assert payment.expires_at > payment.created_at


def test_pending_payment_reserves_the_lowest_price_tier(db):
    first_user = create_payment_user(
        db,
        "first-payment@test.com",
        "111222"
    )
    second_user = create_payment_user(
        db,
        "second-payment@test.com",
        "333"
    )

    event = create_payment_event(
        db,
        tiers=[
            PricingTierCreate(
                name="Early Bird",
                price=50.0,
                stock_limit=1
            ),
            PricingTierCreate(
                name="General",
                price=100.0,
                stock_limit=2
            )
        ]
    )
    zone = event.zones[0]

    first_payment = payment_service.create_payment_intent(
        db,
        event.id,
        first_user.id,
        zone.id
    )
    second_payment = payment_service.create_payment_intent(
        db,
        event.id,
        second_user.id,
        zone.id
    )

    assert first_payment.amount_pen == Decimal("50.00")
    assert second_payment.amount_pen == Decimal("100.00")
    assert first_payment.pricing_tier_id != second_payment.pricing_tier_id


def test_pending_payment_counts_against_user_purchase_limit(db):
    user = create_payment_user(
        db,
        "limit-payment@test.com",
        "111222"
    )
    event = create_payment_event(
        db,
        max_tickets_per_user=1
    )
    zone = event.zones[0]

    payment_service.create_payment_intent(
        db,
        event.id,
        user.id,
        zone.id
    )

    with pytest.raises(HTTPException) as exc:
        payment_service.create_payment_intent(
            db,
            event.id,
            user.id,
            zone.id
        )

    assert exc.value.status_code == 400
    assert "límite máximo" in exc.value.detail

def test_create_payment_intent_user_not_found(db):
    with pytest.raises(HTTPException) as exc:
        payment_service.create_payment_intent(db, 1, 999, 1)
    assert exc.value.status_code == 404

def test_create_payment_intent_event_not_found(db):
    from app.auth.domain.entities import AuthorizedPerson
    db.add(AuthorizedPerson(dni="111", full_name="User"))
    db.commit()
    user = create_payment_user(db, "user@test.com", "111")
    with pytest.raises(HTTPException) as exc:
        payment_service.create_payment_intent(db, 999, user.id, 1)
    assert exc.value.status_code == 404

def test_create_payment_intent_zone_not_found(db):
    from app.auth.domain.entities import AuthorizedPerson
    db.add(AuthorizedPerson(dni="111", full_name="User"))
    db.commit()
    user = create_payment_user(db, "user@test.com", "111")
    event = create_payment_event(db)
    with pytest.raises(HTTPException) as exc:
        payment_service.create_payment_intent(db, event.id, user.id, 999)
    assert exc.value.status_code == 404

def test_get_payment_intent_not_found(db):
    from app.auth.domain.entities import AuthorizedPerson
    db.add(AuthorizedPerson(dni="111", full_name="User"))
    db.commit()
    user = create_payment_user(db, "user@test.com", "111")
    with pytest.raises(HTTPException) as exc:
        payment_service.get_payment_intent_for_user(db, "NONEXISTENT", user.id)
    assert exc.value.status_code == 404

def test_create_event_check(db):
    event = create_payment_event(db)

def test_simulate_payment_detection_demo_disabled(db, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(
        settings,
        "payments_demo_mode",
        False
    )

    with pytest.raises(HTTPException) as exc:
        payment_service.simulate_payment_detection(db, "REF123")

    assert exc.value.status_code == 503

def test_expire_stale_payment_intents_empty(db):
    payment_service.expire_stale_payment_intents(db, datetime.utcnow())

def test_get_payment_intent_for_operator_not_found(db):
    with pytest.raises(HTTPException) as exc:
        payment_service.get_payment_intent_for_operator(db, "NONEXISTENT")
    assert exc.value.status_code == 404
