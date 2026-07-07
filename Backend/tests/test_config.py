import pytest
from pydantic import ValidationError

from app.core.config import Settings


def _build_settings(**overrides) -> Settings:
    values = {
        "database_url": "sqlite:///./test.db",
        "jwt_secret_key": "a" * 32
    }
    values.update(overrides)

    return Settings(**values)


def test_settings_rejects_short_jwt_secret_key():
    with pytest.raises(ValidationError, match="al menos 32 caracteres"):
        _build_settings(jwt_secret_key="clave-corta")


def test_settings_accepts_valid_jwt_secret_key():
    settings = _build_settings()

    assert settings.access_token_expire_minutes == 15


def test_settings_rejects_blank_jwt_issuer():
    with pytest.raises(
        ValidationError,
        match="identificadores JWT no pueden estar vac"
    ):
        _build_settings(jwt_issuer="   ")


def test_settings_rejects_blank_jwt_audience():
    with pytest.raises(
        ValidationError,
        match="identificadores JWT no pueden estar vac"
    ):
        _build_settings(jwt_audience="")


def test_settings_rejects_cors_wildcard():
    with pytest.raises(
        ValidationError,
        match="CORS_ALLOWED_ORIGINS no permite comodines"
    ):
        _build_settings(
            cors_allowed_origins=(
                "https://entrycipher-front-dev.onrender.com,*"
            )
        )


def test_production_rejects_localhost_cors_origin():
    with pytest.raises(
        ValidationError,
        match="localhost"
    ):
        _build_settings(
            app_environment="production",
            cors_allowed_origins="http://localhost:4200"
        )


def test_production_rejects_insecure_http_cors_origin():
    with pytest.raises(
        ValidationError,
        match="HTTPS"
    ):
        _build_settings(
            app_environment="production",
            cors_allowed_origins="http://frontend.example.test"
        )


def test_production_accepts_https_cors_origin_and_normalizes_slash():
    settings = _build_settings(
        app_environment="production",
        cors_allowed_origins=(
            "https://entrycipher-front-dev.onrender.com/"
        )
    )

    assert settings.cors_origins == [
        "https://entrycipher-front-dev.onrender.com"
    ]

def test_settings_rejects_non_positive_access_token_expiration():
    with pytest.raises(
        ValidationError,
        match="ACCESS_TOKEN_EXPIRE_MINUTES debe estar entre 1 y 60"
    ):
        _build_settings(access_token_expire_minutes=0)


def test_settings_rejects_excessive_access_token_expiration():
    with pytest.raises(
        ValidationError,
        match="ACCESS_TOKEN_EXPIRE_MINUTES debe estar entre 1 y 60"
    ):
        _build_settings(access_token_expire_minutes=61)


def test_settings_accepts_secure_access_token_expiration():
    settings = _build_settings(access_token_expire_minutes=15)

    assert settings.access_token_expire_minutes == 15
def test_invalid_app_environment_is_rejected():
    with pytest.raises(ValidationError):
        _build_settings(app_environment="staging")
def test_cors_rejects_unsupported_origin_scheme():
    with pytest.raises(ValidationError):
        _build_settings(
            cors_allowed_origins="ftp://example.com"
        )
def test_cors_rejects_origin_without_host():
    with pytest.raises(ValidationError):
        _build_settings(
            cors_allowed_origins="https://"
        )


def test_cors_rejects_origin_with_path():
    with pytest.raises(ValidationError):
        _build_settings(
            cors_allowed_origins="https://example.com/app"
        )
def test_cors_rejects_origin_with_credentials():
    with pytest.raises(ValidationError):
        _build_settings(
            cors_allowed_origins=(
                "https://user:password@example.com"
            )
        )
@pytest.mark.parametrize(
    "origin",
    [
        "https://example.com?next=/callback",
        "https://example.com#fragment"
    ]
)
def test_cors_rejects_origins_with_query_or_fragment(origin):
    with pytest.raises(ValidationError):
        _build_settings(
            cors_allowed_origins=origin
        )
def test_cors_rejects_invalid_origin_port():
    with pytest.raises(ValidationError):
        _build_settings(
            cors_allowed_origins="https://example.com:invalid"
        )