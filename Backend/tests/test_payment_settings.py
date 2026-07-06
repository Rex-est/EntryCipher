from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def build_settings(**overrides) -> Settings:
    values = {
        "database_url": "sqlite:///./test.db",
        "jwt_secret_key": (
            "test-secret-key-only-for-automated-tests-1234567890"
        )
    }
    values.update(overrides)

    return Settings(**values)


def test_payment_settings_use_safe_sandbox_defaults():
    config = build_settings()

    assert config.payments_demo_mode is True
    assert config.payment_expiry_minutes == 10
    assert config.crypto_usdt_pen_rate == Decimal("3.7500")
    assert config.crypto_confirmations_required == 3


def test_payment_expiry_must_be_between_one_and_sixty_minutes():
    with pytest.raises(ValidationError):
        build_settings(payment_expiry_minutes=0)

    with pytest.raises(ValidationError):
        build_settings(payment_expiry_minutes=61)


def test_exchange_rate_and_confirmations_must_be_valid():
    with pytest.raises(ValidationError):
        build_settings(crypto_usdt_pen_rate="0")

    with pytest.raises(ValidationError):
        build_settings(crypto_confirmations_required=0)