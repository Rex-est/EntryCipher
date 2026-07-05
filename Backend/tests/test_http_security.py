from fastapi.testclient import TestClient

from app.core.config import Settings
from main import create_app


def _build_settings(
    environment: str = "test",
    origins: str = "https://frontend.example.test"
) -> Settings:
    return Settings(
        database_url=(
            "postgresql://test_user:test_password@localhost:5432/"
            "entrycipher_test"
        ),
        jwt_secret_key="a" * 32,
        app_environment=environment,
        cors_allowed_origins=origins
    )


def test_health_response_contains_security_headers():
    app = create_app(_build_settings())
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["permissions-policy"] == (
        "camera=(), microphone=(), geolocation=(), payment=()"
    )


def test_cors_allows_configured_origin_only():
    allowed_origin = "https://frontend.example.test"
    app = create_app(_build_settings(origins=allowed_origin))
    client = TestClient(app)

    response = client.options(
        "/health",
        headers={
            "Origin": allowed_origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization"
        }
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == allowed_origin
    assert response.headers["access-control-allow-credentials"] == "true"
    assert "GET" in response.headers["access-control-allow-methods"]
    assert "authorization" in (
        response.headers["access-control-allow-headers"].lower()
    )


def test_cors_blocks_unconfigured_origin():
    app = create_app(
        _build_settings(origins="https://frontend.example.test")
    )
    client = TestClient(app)

    response = client.options(
        "/health",
        headers={
            "Origin": "https://malicious.example",
            "Access-Control-Request-Method": "GET"
        }
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_production_hides_docs_and_enables_hsts():
    app = create_app(
        _build_settings(
            environment="production",
            origins="https://frontend.example.test"
        )
    )
    client = TestClient(app)

    health_response = client.get("/health")

    assert health_response.status_code == 200
    assert health_response.headers["strict-transport-security"] == (
        "max-age=31536000; includeSubDomains"
    )
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404
    assert client.get("/openapi.json").status_code == 404