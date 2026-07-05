from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    database_url: str
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15

    jwt_issuer: str = "entrycipher-api"
    jwt_audience: str = "entrycipher-frontend"

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret_key(cls, value: str) -> str:
        if len(value.strip()) < 32:
            raise ValueError(
                "JWT_SECRET_KEY debe tener al menos 32 caracteres."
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

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False
    )


settings = Settings()