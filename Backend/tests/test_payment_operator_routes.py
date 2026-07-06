from datetime import datetime

from app.auth.application import auth_service
from app.auth.domain.entities import RoleEnum, User
from app.auth.schemas.request import UserCreate, UserLogin
from app.events.infrastructure import repository as event_repo
from app.events.schemas.request import (
    EventCreate,
    EventZoneCreate,
    PricingTierCreate,
)


def create_authenticated_user(
    db,
    email: str,
    dni: str,
    role: RoleEnum = RoleEnum.USER
):
    auth_service.register_user(
        db,
        UserCreate(
            email=email,
            password="password123",
            dni=dni
        )
    )

    user = db.query(User).filter(
        User.email == email
    ).first()

    user.role = role
    db.commit()

    login = auth_service.authenticate_user(
        db,
        UserLogin(
            email=email,
            password="password123"
        )
    )

    return {
        "Authorization": f"Bearer {login['access_token']}"
    }


def create_operator_test_event(db):
    return event_repo.create_event(
        db,
        EventCreate(
            name="SafeTicket Pay Operator Demo",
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
    )


def test_operator_can_detect_and_advance_payment(client, db):
    buyer_headers = create_authenticated_user(
        db,
        "operator-buyer@test.com",
        "111222"
    )
    operator_headers = create_authenticated_user(
        db,
        "operator@test.com",
        "333",
        RoleEnum.OPERATOR
    )

    event = create_operator_test_event(db)
    zone = event.zones[0]

    create_response = client.post(
        "/api/v1/payments/intents",
        json={
            "event_id": event.id,
            "zone_id": zone.id
        },
        headers=buyer_headers
    )

    reference = create_response.json()["reference"]

    list_response = client.get(
        "/api/v1/payments/operator/intents",
        headers=operator_headers
    )

    detect_response = client.post(
        f"/api/v1/payments/operator/intents/{reference}/detect",
        headers=operator_headers
    )

    confirm_response = client.post(
        f"/api/v1/payments/operator/intents/{reference}/confirmations",
        headers=operator_headers
    )

    assert list_response.status_code == 200
    assert any(
        item["reference"] == reference
        for item in list_response.json()
    )
    assert detect_response.status_code == 200
    assert detect_response.json()["status"] == "PAYMENT_DETECTED"
    assert confirm_response.status_code == 200
    assert confirm_response.json()["status"] == "CONFIRMING"
    assert confirm_response.json()["confirmations"] == 1


def test_regular_user_cannot_operate_payment(client, db):
    buyer_headers = create_authenticated_user(
        db,
        "blocked-operator@test.com",
        "444"
    )

    response = client.get(
        "/api/v1/payments/operator/intents",
        headers=buyer_headers
    )

    assert response.status_code == 403


def test_operator_payment_routes_require_authentication(client):
    response = client.get(
        "/api/v1/payments/operator/intents"
    )

    assert response.status_code == 401