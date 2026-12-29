"""Application settings, loaded from environment variables.

Importing this module must never trigger a database connection or
any other side effect.
"""

from pathlib import Path
from typing import Annotated
from urllib.parse import quote_plus

from pydantic import Field, StringConstraints, ValidationError, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# The single monorepo-root .env is the source of truth for configuration.
# Resolve it by absolute path so the settings load regardless of the current
# working directory: `make dev` (docker compose), `make migrate`/`make seed`
# and `pytest` all run from `backend/`, while a plain `uvicorn`/`python` may
# run from the repo root. settings.py lives at backend/src/config/, so the
# repo root is three parents up.
_ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Environment-driven application settings."""

    model_config = SettingsConfigDict(
        env_file=_ROOT_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        # A missing variable is the normal way an incomplete .env fails, and
        # pydantic's error would otherwise echo every other value it read,
        # the database password and the JWT secret included.
        hide_input_in_errors=True,
    )

    app_name: str = "fastapi-template API"
    environment: str = "development"
    # Required on purpose: every address comes from each environment's .env.
    # A default would point at localhost and fail silently anywhere else. An
    # empty value counts as missing, as it does for compose's `:?`.
    db_host: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    db_port: int
    db_username: str = "admin"
    # Required on purpose: secrets must come from the environment, never code.
    db_password: str
    db_name: str = "react-fastapi-template"
    log_level: str = "INFO"
    # Origins allowed to call the API from a browser (CORS). Required, like
    # the other addresses, and with at least one origin: an empty value would
    # start the API and let CORS block every browser call. Comma-separated in
    # the .env file, e.g. "http://localhost:3000,http://localhost:5173".
    # NoDecode disables pydantic-settings' JSON decoding for this env var so
    # the plain comma-separated string reaches _split_cors_origins below;
    # without it a non-JSON value raises SettingsError at startup.
    cors_allowed_origins: Annotated[list[str], NoDecode, Field(min_length=1)]

    # Required on purpose: the JWT signing secret must come from the
    # environment, never hardcoded.
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_access_token_expires_minutes: int = 60

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def _split_cors_origins(cls, value: object) -> object:
        """Parse a comma-separated CORS_ALLOWED_ORIGINS string from the environment."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def database_url(self) -> str:
        """Async SQLAlchemy URL built from the discrete DB_* variables."""
        return (
            f"postgresql+asyncpg://{self.db_username}:{quote_plus(self.db_password)}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


def describe_configuration_error(error: ValidationError, env_file: Path) -> str:
    """Explain an incomplete configuration: which variables fail and where to fix them.

    Only each variable's name and pydantic's reason are used, never its value:
    the configuration holds the database password and the JWT secret.
    """
    problems = [f"  - {str(item['loc'][0]).upper()}: {item['msg']}" for item in error.errors()]
    if env_file.is_file():
        hint = f"Fix them in {env_file}. Every required variable is in .env.example."
    else:
        hint = (
            f"There is no {env_file}. Create it with `make setup`, or copy .env.example to .env, "
            "or set the variables in the environment."
        )
    return "\n".join(["Invalid configuration, the backend cannot start:", *problems, hint])


def load_settings() -> Settings:
    """Build the settings, or stop the process with a readable message instead of a traceback."""
    try:
        # mypy can't know that the required fields (addresses and secrets) arrive via .env.
        return Settings()  # type: ignore[call-arg]
    except ValidationError as error:
        raise SystemExit(describe_configuration_error(error, _ROOT_ENV_FILE)) from None


settings = load_settings()
