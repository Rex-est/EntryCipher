import pytest
from fastapi.testclient import TestClient
from main import app
from app.auth.domain.entities import RoleEnum, User, AuthorizedPerson
from app.auth.schemas.request import UserCreate, UserLogin
from app.auth.application import auth_service
from app.events.infrastructure import repository as event_repo
from app.events.schemas.request import EventCreate, EventZoneCreate, PricingTierCreate
from datetime import datetime
from shared.database.connection import get_db

client = TestClient(app)

@pytest.fixture
def client_with_auth(db):
    def override_get_db():
        yield db
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

@pytest.fixture
def auth_headers(db, client_with_auth):
    dni = "12345678"
    db.add(AuthorizedPerson(dni=dni, full_name="User"))
    db.commit()
    
    auth_service.register_user(db, UserCreate(email="user@test.com", password="password123", dni=dni))
    login = auth_service.authenticate_user(db, UserLogin(email="user@test.com", password="password123"))
    return {"Authorization": f"Bearer {login['access_token']}"}

def test_purchase_ticket(db, client_with_auth, auth_headers):
    # Setup Event
    event_data = EventCreate(
        name="Test", location="Loc", date=datetime.utcnow(),
        zones=[EventZoneCreate(name="Zone", total_capacity=10, tiers=[PricingTierCreate(name="T1", price=10, stock_limit=1)])]
    )
    event = event_repo.create_event(db, event_data)
    
    response = client_with_auth.post("/api/v1/tickets/buy", json={"event_id": event.id, "zone_id": event.zones[0].id}, headers=auth_headers)
    assert response.status_code == 200
    assert "ticket_code" in response.json()

def test_list_my_tickets(db, client_with_auth, auth_headers):
    response = client_with_auth.get("/api/v1/tickets/my-tickets", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

# We need an operator user for validation tests
@pytest.fixture
def operator_headers(db, client_with_auth):
    dni = "88888888"
    db.add(AuthorizedPerson(dni=dni, full_name="Operator"))
    db.commit()
    
    auth_service.register_user(db, UserCreate(email="op@test.com", password="password123", dni=dni))
    op = db.query(User).filter(User.email == "op@test.com").first()
    op.role = RoleEnum.OPERATOR
    db.commit()
    
    login = auth_service.authenticate_user(db, UserLogin(email="op@test.com", password="password123"))
    return {"Authorization": f"Bearer {login['access_token']}"}

def test_validate_qr_as_operator(db, client_with_auth, auth_headers, operator_headers):
    # Need a valid ticket
    event_data = EventCreate(
        name="Test", location="Loc", date=datetime.utcnow(),
        zones=[EventZoneCreate(name="Zone", total_capacity=10, tiers=[PricingTierCreate(name="T1", price=10, stock_limit=1)])]
    )
    event = event_repo.create_event(db, event_data)
    ticket_resp = client_with_auth.post("/api/v1/tickets/buy", json={"event_id": event.id, "zone_id": event.zones[0].id}, headers=auth_headers)
    ticket_code = ticket_resp.json()["ticket_code"]
    
    # Get dynamic token
    qr_resp = client_with_auth.get(f"/api/v1/tickets/generate-qr/{ticket_code}", headers=auth_headers)
    token = qr_resp.json()["dynamic_token"]
    
    # Validate
    val_resp = client_with_auth.post("/api/v1/tickets/validate", json={"ticket_code": ticket_code, "dynamic_token": token}, headers=operator_headers)
    assert val_resp.status_code == 200
    assert val_resp.json()["status"] == "SUCCESS"
