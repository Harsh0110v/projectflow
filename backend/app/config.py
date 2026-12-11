from pathlib import Path

from pydantic import Field, SecretStr

from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):

    # Database configuration

    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: SecretStr

    # Authentication configuration

    jwt_secret_key: SecretStr = Field(
        min_length=32,
    )

    jwt_algorithm: str = "HS256"

    access_token_expire_minutes: int = Field(
        default=30,
        gt=0,
    )

    # AI provider configuration

    gemini_api_key: SecretStr | None = None

    gemini_model: str = "gemini-3.5-flash-lite"

    gemini_timeout_seconds: float = Field(
        default=30.0,
        gt=0,
        le=120,
    )

    gemini_max_retries: int = Field(
        default=2,
        ge=0,
        le=3,
    )

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
