import pytest
from fastapi.testclient import TestClient
from main import app
from app.auth.domain.entities import RoleEnum, User, AuthorizedPerson
from app.auth.schemas.request import UserCreate, UserLogin
from app.auth.application import auth_service
from shared.database.connection import get_db

@pytest.fixture
def client_with_auth(db):
    def override_get_db():
        yield db
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

@pytest.fixture
def admin_headers(db, client_with_auth):
    # Setup admin user
    db.add(AuthorizedPerson(dni="00000000", full_name="Admin"))
    db.commit()
    
    auth_service.register_user(db, UserCreate(email="admin@test.com", password="password123", dni="00000000"))
    admin = db.query(User).filter(User.email == "admin@test.com").first()
    admin.role = RoleEnum.ADMIN
    db.commit()
    
    login = auth_service.authenticate_user(db, UserLogin(email="admin@test.com", password="password123"))
    return {"Authorization": f"Bearer {login['access_token']}"}

def test_get_dashboard_analytics_as_admin(client_with_auth, admin_headers):
    response = client_with_auth.get("/api/v1/admin/analytics", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert "total_sales" in data
    assert "revenue" in data

def test_list_buyers_as_admin(client_with_auth, admin_headers):
    response = client_with_auth.get("/api/v1/admin/buyers", headers=admin_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_toggle_user_status_as_admin(db, client_with_auth, admin_headers):
    # Setup a buyer
    db.add(AuthorizedPerson(dni="11111111", full_name="Buyer"))
    db.commit()
    auth_service.register_user(db, UserCreate(email="buyer@test.com", password="pwd", dni="11111111"))
    buyer = db.query(User).filter(User.email == "buyer@test.com").first()
    
    response = client_with_auth.post(f"/api/v1/admin/users/{buyer.id}/toggle-status", headers=admin_headers)
    assert response.status_code == 200
    
    db.refresh(buyer)
    assert buyer.is_active is False
