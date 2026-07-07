from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    database_url: str
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15

    jwt_issuer: str = "entrycipher-api"
    jwt_audience: str = "entrycipher-frontend"

    app_environment: str = "development"

    # SafeTicket Pay - Crypto Sandbox
    payments_demo_mode: bool = True
    payment_expiry_minutes: int = 10
    crypto_usdt_pen_rate: Decimal = Decimal("3.7500")
    crypto_confirmations_required: int = 3

    cors_allowed_origins: str = (
        "http://localhost:4200,"
        "http://127.0.0.1:4200,"
        "http://localhost:5173,"
        "http://127.0.0.1:5173"
    )

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret_key(cls, value: str) -> str:
        if len(value.strip()) < 32:
            raise ValueError(
                "JWT_SECRET_KEY debe tener al menos 32 caracteres."
            )

        return value

    @field_validator("access_token_expire_minutes")
    @classmethod
    def validate_access_token_expire_minutes(
        cls,
        value: int
    ) -> int:
        if not 1 <= value <= 60:
            raise ValueError(
                "ACCESS_TOKEN_EXPIRE_MINUTES debe estar entre 1 y 60."
            )

        return value

    @field_validator("jwt_issuer", "jwt_audience")
    @classmethod
    def validate_jwt_claim_identifier(cls, value: str) -> str:
        identifier = value.strip()

        if not identifier:
            raise ValueError(
                "Los identificadores JWT no pueden estar vacíos."
            )

        return identifier

    @field_validator("app_environment")
    @classmethod
    def validate_app_environment(cls, value: str) -> str:
        environment = value.strip().lower()

        if environment not in {"development", "test", "production"}:
            raise ValueError(
                "APP_ENVIRONMENT debe ser development, test o production."
            )

        return environment

    @field_validator("payment_expiry_minutes")
    @classmethod
    def validate_payment_expiry_minutes(cls, value: int) -> int:
        if not 1 <= value <= 60:
            raise ValueError(
                "PAYMENT_EXPIRY_MINUTES debe estar entre 1 y 60."
            )

        return value

    @field_validator("crypto_usdt_pen_rate")
    @classmethod
    def validate_crypto_usdt_pen_rate(cls, value: Decimal) -> Decimal:
        if value <= Decimal("0"):
            raise ValueError(
                "CRYPTO_USDT_PEN_RATE debe ser mayor que cero."
            )

        return value

    @field_validator("crypto_confirmations_required")
    @classmethod
    def validate_crypto_confirmations_required(
        cls,
        value: int
    ) -> int:
        if not 1 <= value <= 12:
            raise ValueError(
                "CRYPTO_CONFIRMATIONS_REQUIRED debe estar entre 1 y 12."
            )

        return value

    @staticmethod
    def _is_valid_cors_origin(origin: str) -> bool:
        parsed = urlparse(origin)

        try:
            _ = parsed.port
        except ValueError:
            return False

        return (
            parsed.scheme in {"http", "https"}
            and parsed.hostname is not None
            and parsed.username is None
            and parsed.password is None
            and not parsed.path
            and not parsed.params
            and not parsed.query
            and not parsed.fragment
        )

    @field_validator("cors_allowed_origins")
    @classmethod
    def validate_cors_allowed_origins(cls, value: str) -> str:
        origins = [
            origin.strip().rstrip("/")
            for origin in value.split(",")
            if origin.strip()
        ]

        if not origins:
            raise ValueError(
                "CORS_ALLOWED_ORIGINS debe contener al menos un origen."
            )

        if any("*" in origin for origin in origins):
            raise ValueError(
                "CORS_ALLOWED_ORIGINS no permite comodines."
            )

        if any(
            not cls._is_valid_cors_origin(origin)
            for origin in origins
        ):
            raise ValueError(
                "Cada origen CORS debe ser una URL http/https válida "
                "sin ruta, parámetros ni fragmentos."
            )

        return ",".join(origins)

    @property
    def cors_origins(self) -> list[str]:
        return self.cors_allowed_origins.split(",")

    @property
    def is_production(self) -> bool:
        return self.app_environment == "production"

    @model_validator(mode="after")
    def validate_production_cors(self):
        if not self.is_production:
            return self

        if any(
            origin.startswith(("http://localhost", "http://127.0.0.1"))
            for origin in self.cors_origins
        ):
            raise ValueError(
                "Producción no puede usar origenes localhost en CORS."
            )

        if any(
            not origin.startswith("https://")
            for origin in self.cors_origins
        ):
            raise ValueError(
                "Producción debe usar únicamente origenes HTTPS en CORS."
            )

        return self

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False
    )


settings = Settings()