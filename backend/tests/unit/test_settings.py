"""Unit tests for Settings: required values, parsing and database_url composition."""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError
from sqlalchemy import make_url
from src.config.settings import Settings, describe_configuration_error, load_settings

_BACKEND_DIR = Path(__file__).resolve().parents[2]

# Every value Settings refuses to default: the addresses and the secrets.
# Distinctive strings, so a test can tell whether an error message echoes them.
_REQUIRED: dict[str, Any] = {
    "db_host": "db.required.test",
    "db_port": 6543,
    "db_password": "required-db-password",
    "jwt_secret_key": "required-jwt-secret",
    "cors_allowed_origins": "http://app.required.test",
}


def make_settings(**overrides: Any) -> Settings:
    """Build Settings isolated from the developer's real .env file."""
    values = {**_REQUIRED, **overrides}
    # mypy doesn't know pydantic-settings' _env_file init kwarg.
    return Settings(_env_file=None, **values)  # type: ignore[call-arg]


def settings_without(field: str) -> Settings:
    """Build Settings with every required value except `field`."""
    values = {name: value for name, value in _REQUIRED.items() if name != field}
    return Settings(_env_file=None, **values)  # type: ignore[call-arg]


def validation_error_for(monkeypatch: pytest.MonkeyPatch, **values: Any) -> ValidationError:
    """The error Settings raises when `values` is everything it can read."""
    for field in Settings.model_fields:
        monkeypatch.delenv(field.upper(), raising=False)
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, **values)  # type: ignore[call-arg]
    return exc_info.value


def run_in_backend_copy(
    arguments: list[str], tmp_path: Path, variables: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Run this interpreter in a copy of the backend, configured only by `variables`.

    The root .env the copy resolves is tmp_path/.env, never the developer's one.
    """
    backend = tmp_path / "backend"
    ignore = shutil.ignore_patterns("__pycache__")
    shutil.copytree(_BACKEND_DIR / "src", backend / "src", ignore=ignore)
    shutil.copytree(_BACKEND_DIR / "alembic", backend / "alembic", ignore=ignore)
    shutil.copy(_BACKEND_DIR / "alembic.ini", backend)
    environment = {
        name: value
        for name, value in os.environ.items()
        if name.lower() not in Settings.model_fields and name != "PYTHONPATH"
    }
    return subprocess.run(  # noqa: S603 - fixed arguments, this interpreter
        [sys.executable, *arguments],
        cwd=backend,
        env={**environment, **(variables or {})},
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_database_url_composed_from_discrete_fields() -> None:
    # Arrange
    settings = make_settings(
        db_host="db.example.com",
        db_port=5433,
        db_username="alice",
        db_password="secret",
        db_name="catalogue_test",
    )

    # Act
    url = settings.database_url

    # Assert
    assert url == "postgresql+asyncpg://alice:secret@db.example.com:5433/catalogue_test"


def test_database_url_when_password_has_special_chars_is_url_encoded() -> None:
    # Arrange
    settings = make_settings(
        db_username="alice",
        db_password="p@ss:w/rd+1",
        db_name="catalogue_test",
    )

    # Act
    url = settings.database_url

    # Assert
    assert "p%40ss%3Aw%2Frd%2B1" in url
    assert "p@ss:w/rd+1" not in url


@pytest.mark.parametrize("field", sorted(_REQUIRED))
def test_settings_when_required_value_missing_raises_validation_error(
    field: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange — addresses and secrets must come from the environment, so
    # instantiating without one of them anywhere must fail loudly instead of
    # falling back to localhost. The process env is a source too: clear it.
    monkeypatch.delenv(field.upper(), raising=False)

    # Act
    with pytest.raises(ValidationError) as exc_info:
        settings_without(field)

    # Assert — the error names the missing value
    errors = exc_info.value.errors()
    assert [error["loc"] for error in errors] == [(field,)]
    assert errors[0]["type"] == "missing"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("db_host", ""),
        ("db_host", "   "),
        ("cors_allowed_origins", ""),
        ("cors_allowed_origins", " , "),
    ],
)
def test_settings_when_address_is_empty_raises_validation_error(field: str, value: str) -> None:
    # Arrange — `KEY=` in a .env is as missing as no key at all: compose's `:?`
    # and the frontend's check both reject it, so the backend must too.

    # Act
    with pytest.raises(ValidationError) as exc_info:
        make_settings(**{field: value})

    # Assert
    assert [error["loc"] for error in exc_info.value.errors()] == [(field,)]


def test_settings_error_when_value_missing_does_not_echo_other_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange — pydantic prints the whole input next to a missing field
    # unless told not to, and that input holds the secrets read from .env.
    monkeypatch.delenv("CORS_ALLOWED_ORIGINS", raising=False)

    # Act
    with pytest.raises(ValidationError) as exc_info:
        settings_without("cors_allowed_origins")

    # Assert
    message = str(exc_info.value)
    assert "cors_allowed_origins" in message
    for field, value in _REQUIRED.items():
        if field != "cors_allowed_origins":
            assert str(value) not in message


def test_settings_jwt_defaults() -> None:
    # Arrange / Act
    settings = make_settings()

    # Assert
    assert settings.jwt_algorithm == "HS256"
    assert settings.jwt_access_token_expires_minutes == 60


def test_cors_allowed_origins_parses_comma_separated_string() -> None:
    # Arrange / Act — extra whitespace and a trailing empty entry must be
    # stripped and ignored, mirroring what a human would type in .env.
    settings = make_settings(cors_allowed_origins="http://a.com, http://b.com")

    # Assert
    assert settings.cors_allowed_origins == ["http://a.com", "http://b.com"]


def test_cors_allowed_origins_ignores_blank_entries() -> None:
    # Arrange / Act
    settings = make_settings(cors_allowed_origins="http://a.com, ,")

    # Assert
    assert settings.cors_allowed_origins == ["http://a.com"]


def test_cors_allowed_origins_parsed_from_env_var(monkeypatch: pytest.MonkeyPatch) -> None:
    # Arrange — the real EnvSettingsSource path (a CORS_ALLOWED_ORIGINS env var),
    # which crashed the container: a complex list[str] field is JSON-decoded by
    # the env source before the validator runs. NoDecode must keep it working.
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000, https://foo.com")

    # Act — _env_file=None only disables the .env file, not the process env source
    settings = settings_without("cors_allowed_origins")

    # Assert
    assert settings.cors_allowed_origins == ["http://localhost:3000", "https://foo.com"]


def test_env_file_is_resolved_to_the_monorepo_root_absolutely() -> None:
    # Arrange — the configured env_file must be an absolute path to the single
    # root .env so settings load no matter the CWD (make seed/migrate and
    # pytest run from backend/, uvicorn/python may run from the repo root).
    env_file = Path(Settings.model_config["env_file"])  # type: ignore[arg-type]

    # Act / Assert
    assert env_file.is_absolute()
    assert env_file.name == ".env"
    # Its parent is the monorepo root: it holds the Makefile and the backend/ dir.
    assert (env_file.parent / "Makefile").is_file()
    assert (env_file.parent / "backend").is_dir()


def test_describe_configuration_error_without_env_file_names_all_missing_and_how_to_create_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange
    error = validation_error_for(monkeypatch)
    env_file = tmp_path / ".env"

    # Act
    message = describe_configuration_error(error, env_file)

    # Assert - names as they are written in a .env file
    for field in _REQUIRED:
        assert field.upper() in message
    assert f"There is no {env_file}" in message
    assert ".env.example" in message


def test_describe_configuration_error_with_incomplete_env_file_says_to_fix_it_there(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange
    values = {name: value for name, value in _REQUIRED.items() if name != "jwt_secret_key"}
    error = validation_error_for(monkeypatch, **values)
    env_file = tmp_path / ".env"
    env_file.touch()

    # Act
    message = describe_configuration_error(error, env_file)

    # Assert
    assert "JWT_SECRET_KEY" in message
    assert "DB_PASSWORD" not in message
    assert f"Fix them in {env_file}" in message
    assert "There is no" not in message


def test_describe_configuration_error_never_contains_configured_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange - one invalid value, one missing, and secrets that are fine
    values = {**_REQUIRED, "db_port": "not-a-port-value"}
    del values["db_host"]
    error = validation_error_for(monkeypatch, **values)

    # Act
    message = describe_configuration_error(error, tmp_path / ".env")

    # Assert
    assert "DB_HOST" in message
    assert "DB_PORT" in message
    for value in values.values():
        assert str(value) not in message


def test_load_settings_when_configuration_is_incomplete_exits_with_the_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange - neither the process env nor any .env file provides a value
    for field in Settings.model_fields:
        monkeypatch.delenv(field.upper(), raising=False)
    monkeypatch.setitem(Settings.model_config, "env_file", None)

    # Act
    with pytest.raises(SystemExit) as exc_info:
        load_settings()

    # Assert - a string code is printed to stderr and exits with status 1
    assert isinstance(exc_info.value.code, str)
    assert "DB_PASSWORD" in exc_info.value.code
    assert exc_info.value.__suppress_context__ is True


# Runs the real `alembic upgrade head --sql` and prints the URL env.py hands to
# Alembic, which offline mode otherwise never shows.
_ALEMBIC_OFFLINE_PRINTING_URL = """
from alembic.config import main
from alembic.runtime.environment import EnvironmentContext

configure = EnvironmentContext.configure


def printing_configure(self, *args, **kwargs):
    print("URL=" + kwargs["url"])
    configure(self, *args, **kwargs)


EnvironmentContext.configure = printing_configure
main(["upgrade", "head", "--sql"])
"""


@pytest.mark.parametrize(
    "password", ["p@ss%word", "pass word"], ids=["percent-encoded", "with-space"]
)
def test_migrations_when_password_has_special_chars_receive_the_original_password(
    password: str, tmp_path: Path
) -> None:
    # Arrange - offline mode, so no database is needed
    variables = {name.upper(): str(value) for name, value in _REQUIRED.items()}
    variables["DB_PASSWORD"] = password

    # Act
    result = run_in_backend_copy(["-c", _ALEMBIC_OFFLINE_PRINTING_URL], tmp_path, variables)

    # Assert
    assert result.returncode == 0, result.stderr
    url = next(line for line in result.stdout.splitlines() if line.startswith("URL="))
    assert make_url(url.removeprefix("URL=")).password == password


@pytest.mark.parametrize(
    "command",
    [["-m", "src.config.settings"], ["-m", "alembic", "upgrade", "head"]],
    ids=["backend", "migrations"],
)
@pytest.mark.parametrize("has_env_file", [False, True], ids=["no-env-file", "incomplete-env-file"])
def test_startup_when_configuration_is_incomplete_stops_without_traceback(
    command: list[str], has_env_file: bool, tmp_path: Path
) -> None:
    # Arrange
    env_file = tmp_path / ".env"
    if has_env_file:
        env_file.write_text(
            "DB_PASSWORD=file-db-password\nJWT_SECRET_KEY=file-jwt-secret\n"
            "DB_PORT=not-a-port-value\n",
            encoding="utf-8",
        )

    # Act
    result = run_in_backend_copy(command, tmp_path)

    # Assert
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "Traceback" not in output
    assert "Invalid configuration" in output
    for variable in ("DB_HOST", "CORS_ALLOWED_ORIGINS"):
        assert variable in output
    if has_env_file:
        assert f"Fix them in {env_file}" in output
        assert "DB_PORT" in output
        for value in ("file-db-password", "file-jwt-secret", "not-a-port-value"):
            assert value not in output
    else:
        assert f"There is no {env_file}" in output
        assert "DB_PASSWORD" in output
        assert "JWT_SECRET_KEY" in output
