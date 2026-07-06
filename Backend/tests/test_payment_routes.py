from datetime import datetime
from decimal import Decimal

from app.auth.application import auth_service
from app.auth.domain.entities import User
from app.auth.schemas.request import UserCreate, UserLogin
from app.events.infrastructure import repository as event_repo
from app.events.schemas.request import (
    EventCreate,
    EventZoneCreate,
    PricingTierCreate,
)


def create_authenticated_user(db, email: str, dni: str):
    auth_service.register_user(
        db,
        UserCreate(
            email=email,
            password="password123",
            dni=dni
        )
    )

    login = auth_service.authenticate_user(
        db,
        UserLogin(
            email=email,
            password="password123"
        )
    )

    user = db.query(User).filter(
        User.email == email
    ).first()

    headers = {
        "Authorization": f"Bearer {login['access_token']}"
    }

    return user, headers


def create_route_test_event(db):
    event_data = EventCreate(
        name="SafeTicket Pay Demo",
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


def test_authenticated_user_can_create_payment_intent(client, db):
    _, headers = create_authenticated_user(
        db,
        "route-payment@test.com",
        "111222"
    )
    event = create_route_test_event(db)
    zone = event.zones[0]

    response = client.post(
        "/api/v1/payments/intents",
        json={
            "event_id": event.id,
            "zone_id": zone.id
        },
        headers=headers
    )

    assert response.status_code == 201

    payload = response.json()

    assert payload["reference"].startswith("ECP-")
    assert payload["status"] == "PENDING"
    assert Decimal(str(payload["amount_pen"])) == Decimal("75.00")
    assert Decimal(str(payload["amount_usdt"])) == Decimal("20.000000")
    assert payload["currency"] == "USDT"
    assert payload["is_demo"] is True


def test_user_can_only_read_own_payment_intent(client, db):
    _, owner_headers = create_authenticated_user(
        db,
        "payment-owner@test.com",
        "111222"
    )
    _, other_headers = create_authenticated_user(
        db,
        "payment-other@test.com",
        "333"
    )

    event = create_route_test_event(db)
    zone = event.zones[0]

    create_response = client.post(
        "/api/v1/payments/intents",
        json={
            "event_id": event.id,
            "zone_id": zone.id
        },
        headers=owner_headers
    )

    reference = create_response.json()["reference"]

    owner_response = client.get(
        f"/api/v1/payments/intents/{reference}",
        headers=owner_headers
    )

    other_response = client.get(
        f"/api/v1/payments/intents/{reference}",
        headers=other_headers
    )

    assert owner_response.status_code == 200
    assert owner_response.json()["reference"] == reference
    assert other_response.status_code == 404


def test_payment_intent_endpoint_requires_authentication(client, db):
    event = create_route_test_event(db)
    zone = event.zones[0]

    response = client.post(
        "/api/v1/payments/intents",
        json={
            "event_id": event.id,
            "zone_id": zone.id
        }
    )

    assert response.status_code == 401