import pytest
from app.auth.application import auth_service
from app.auth.schemas.request import UserCreate
from app.events.infrastructure import repository as event_repo
from app.events.schemas.request import EventCreate, EventZoneCreate, PricingTierCreate
from app.tickets.application import ticket_service
from fastapi import HTTPException
from datetime import datetime

def test_intelligent_purchase_logic(db):
    # 1. Crear Usuario
    user = auth_service.register_user(db, UserCreate(email="buyer@test.com", password="pwd", dni="111222"))

    # 2. Crear Evento Complejo con Tiers
    event_data = EventCreate(
        name="Test Fest", location="Local", date=datetime.utcnow(),
        max_tickets_per_user=2,
        zones=[
            EventZoneCreate(
                name="VIP", total_capacity=10, is_numbered=False,
                tiers=[
                    PricingTierCreate(name="Early", price=50.0, stock_limit=1),
                    PricingTierCreate(name="General", price=100.0, stock_limit=5)
                ]
            )
        ]
    )
    db_event = event_repo.create_event(db, event_data)
    zone_id = db_event.zones[0].id

    # 3. COMPRA 1: Debería asignar precio Early Bird (50.0)
    ticket1 = ticket_service.buy_ticket(db, db_event.id, user.id, zone_id)
    assert ticket1.price_paid == 50.0

    # 4. COMPRA 2: El Early Bird tiene stock 1, así que ahora debería saltar a General (100.0)
    ticket2 = ticket_service.buy_ticket(db, db_event.id, user.id, zone_id)
    assert ticket2.price_paid == 100.0

    # 5. COMPRA 3: Límite por usuario es 2. Debería lanzar error.
    with pytest.raises(HTTPException) as exc:
        ticket_service.buy_ticket(db, db_event.id, user.id, zone_id)
    assert "límite máximo" in exc.value.detail

def test_sold_out_zone(db):
    user = auth_service.register_user(db, UserCreate(email="soldout@test.com", password="pwd", dni="333"))
    
    # Evento con una sola entrada en stock total
    event_data = EventCreate(
        name="SoldOut Show", location="Local", date=datetime.utcnow(),
        zones=[
            EventZoneCreate(
                name="General", total_capacity=1, is_numbered=False,
                tiers=[PricingTierCreate(name="Fase 1", price=10, stock_limit=1)]
            )
        ]
    )
    db_event = event_repo.create_event(db, event_data)
    zone_id = db_event.zones[0].id

    # Agotar stock
    ticket_service.buy_ticket(db, db_event.id, user.id, zone_id)

    # Intentar comprar sin stock
    user2 = auth_service.register_user(db, UserCreate(email="user2@test.com", password="pwd", dni="444"))
    with pytest.raises(HTTPException) as exc:
        ticket_service.buy_ticket(db, db_event.id, user2.id, zone_id)
    assert "Sold Out" in exc.value.detail

def test_buy_ticket_event_not_found(db):
    with pytest.raises(HTTPException) as exc:
        ticket_service.buy_ticket(db, 999, 1, 1)
    assert exc.value.status_code == 404

def test_buy_ticket_zone_not_found(db):
    event_data = EventCreate(name="Event", location="Loc", date=datetime.utcnow())
    db_event = event_repo.create_event(db, event_data)
    with pytest.raises(HTTPException) as exc:
        ticket_service.buy_ticket(db, db_event.id, 1, 999)
    assert exc.value.status_code == 404

def test_buy_ticket_presale_not_started(db, monkeypatch):
    from datetime import timedelta
    event_data = EventCreate(
        name="Event", location="Loc", date=datetime.utcnow(),
        start_presale_date=datetime.utcnow() + timedelta(days=1),
        zones=[EventZoneCreate(name="Zone", total_capacity=10, tiers=[PricingTierCreate(name="T1", price=10, stock_limit=1)])]
    )
    db_event = event_repo.create_event(db, event_data)
    with pytest.raises(HTTPException) as exc:
        ticket_service.buy_ticket(db, db_event.id, 1, db_event.zones[0].id)
    assert "venta aún no ha comenzado" in exc.value.detail

def test_buy_ticket_ended(db, monkeypatch):
    from datetime import timedelta
    event_data = EventCreate(
        name="Event", location="Loc", date=datetime.utcnow(),
        end_publish_date=datetime.utcnow() - timedelta(days=1),
        zones=[EventZoneCreate(name="Zone", total_capacity=10, tiers=[PricingTierCreate(name="T1", price=10, stock_limit=1)])]
    )
    db_event = event_repo.create_event(db, event_data)
    with pytest.raises(HTTPException) as exc:
        ticket_service.buy_ticket(db, db_event.id, 1, db_event.zones[0].id)
    assert "venta para este evento ha finalizado" in exc.value.detail

@pytest.fixture
def setup_ticket(db):
    from app.auth.domain.entities import AuthorizedPerson
    # Add our test DNI so registration passes
    auth_person = AuthorizedPerson(dni="555", full_name="Test User")
    db.add(auth_person)
    db.commit()
    
    user = auth_service.register_user(db, UserCreate(email="qrtest@test.com", password="pwd", dni="555"))
    event_data = EventCreate(
        name="QR Event", location="Loc", date=datetime.utcnow(),
        zones=[EventZoneCreate(name="Zone", total_capacity=10, tiers=[PricingTierCreate(name="T1", price=10, stock_limit=1)])]
    )
    db_event = event_repo.create_event(db, event_data)
    ticket = ticket_service.buy_ticket(db, db_event.id, user.id, db_event.zones[0].id)
    return db, user.id, ticket

def test_get_my_tickets(setup_ticket):
    db, user_id, ticket = setup_ticket
    tickets = ticket_service.get_my_tickets(db, user_id)
    assert len(tickets) == 1
    assert tickets[0].id == ticket.id

def test_get_dynamic_qr_token_success(setup_ticket):
    db, user_id, ticket = setup_ticket
    result = ticket_service.get_dynamic_qr_token(db, ticket.ticket_code, user_id)
    assert "dynamic_token" in result
    assert "expires_in" in result
    assert ticket.ticket_code in result["qr_payload"]

def test_get_dynamic_qr_token_not_found(db):
    with pytest.raises(HTTPException) as exc:
        ticket_service.get_dynamic_qr_token(db, "invalid_code", 1)
    assert exc.value.status_code == 404

def test_get_dynamic_qr_token_already_used(setup_ticket):
    db, user_id, ticket = setup_ticket
    # Mark as used
    ticket.is_used = True
    db.commit()
    with pytest.raises(HTTPException) as exc:
        ticket_service.get_dynamic_qr_token(db, ticket.ticket_code, user_id)
    assert exc.value.status_code == 409

def test_validate_dynamic_ticket_success(setup_ticket):
    db, user_id, ticket = setup_ticket
    # Generate token first
    token_data = ticket_service.get_dynamic_qr_token(db, ticket.ticket_code, user_id)
    token = token_data["dynamic_token"]
    
    # Validate
    result = ticket_service.validate_dynamic_ticket(db, ticket.ticket_code, token)
    assert result["status"] == "SUCCESS"
    assert result["ticket"]["price"] == 10.0
    
    # Verify it's used
    db.refresh(ticket)
    assert ticket.is_used is True

def test_validate_dynamic_ticket_invalid_token(setup_ticket):
    db, user_id, ticket = setup_ticket
    with pytest.raises(HTTPException) as exc:
        ticket_service.validate_dynamic_ticket(db, ticket.ticket_code, "000000")
    assert exc.value.status_code == 401
