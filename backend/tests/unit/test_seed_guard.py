"""Unit tests for the development-only guard of `seed.py` (issue #14).

The seed creates accounts that share one published password, so it must refuse
to run outside development before it opens a database session. None of these
tests touches a database: `_run` is replaced by a recording fake.

This file is deleted together with `seed.py` by `scripts/init-template.sh
--no-example`; keep its name.
"""

from types import SimpleNamespace

import pytest
import seed


class _RunSpy:
    """Stand-in for `seed._run` that records calls instead of opening a session."""

    def __init__(self) -> None:
        self.calls = 0

    async def __call__(self) -> None:
        self.calls += 1


def _use_environment(monkeypatch: pytest.MonkeyPatch, environment: str) -> _RunSpy:
    """Point `seed.settings` at `environment` and swap `_run` for a spy."""
    spy = _RunSpy()
    monkeypatch.setattr(seed, "settings", SimpleNamespace(environment=environment))
    monkeypatch.setattr(seed, "_run", spy)
    return spy


@pytest.mark.parametrize("environment", ["production", "staging", "", "banana", "prod"])
def test_refuse_outside_development_when_not_development_exits_naming_environment(
    environment: str,
) -> None:
    # Arrange - an environment that is not a development alias

    # Act
    with pytest.raises(SystemExit) as exc_info:
        seed._refuse_outside_development(environment)

    # Assert - a message (so a non-zero exit code) that names the environment
    # and tells the developer to use development
    assert isinstance(exc_info.value.code, str)
    assert repr(environment) in exc_info.value.code
    assert "development" in exc_info.value.code


@pytest.mark.parametrize(
    "environment",
    ["development", "dev", "local", "DEV", "Development", "  local  ", " DEVELOPMENT\t"],
)
def test_refuse_outside_development_when_development_alias_returns(environment: str) -> None:
    # Arrange - every development alias, with case and whitespace variants

    # Act / Assert - no exception
    seed._refuse_outside_development(environment)


@pytest.mark.parametrize("environment", ["production", "staging", "", "unknown"])
def test_main_when_not_development_exits_before_any_database_access(
    monkeypatch: pytest.MonkeyPatch, environment: str
) -> None:
    # Arrange
    spy = _use_environment(monkeypatch, environment)

    # Act
    with pytest.raises(SystemExit) as exc_info:
        seed.main()

    # Assert
    assert exc_info.value.code
    assert spy.calls == 0


@pytest.mark.parametrize("environment", ["development", "dev", "local", "  DEV "])
def test_main_when_development_runs_the_seed(
    monkeypatch: pytest.MonkeyPatch, environment: str
) -> None:
    # Arrange
    spy = _use_environment(monkeypatch, environment)

    # Act
    seed.main()

    # Assert
    assert spy.calls == 1
