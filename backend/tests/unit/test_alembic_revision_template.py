"""A newly generated Alembic revision passes the project's linter and formatter.

The revision is generated from the real template, alembic.ini hooks and ruff
config, copied to a temporary backend so nothing lands in alembic/versions/ and
no database is needed.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import Script, ScriptDirectory

_BACKEND_DIR = Path(__file__).resolve().parents[2]

# Laid out as autogenerate renders it: not the project's format.
_UPGRADE = """op.create_table('widgets',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )"""
_DOWNGRADE = "op.drop_table('widgets')"


def _generate_revision(backend: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Generate a revision in a copy of the backend and return its file."""
    (backend / "alembic" / "versions").mkdir(parents=True)
    (backend / "src").mkdir()
    for name in ("alembic.ini", "pyproject.toml", "alembic/script.py.mako"):
        shutil.copy(_BACKEND_DIR / name, backend / name)
    # alembic.ini holds relative paths, and alembic prepends one to sys.path.
    monkeypatch.chdir(backend)
    monkeypatch.setattr(sys, "path", list(sys.path))

    script = ScriptDirectory.from_config(Config("alembic.ini")).generate_revision(
        "abc123def456", "add widgets", upgrades=_UPGRADE, downgrades=_DOWNGRADE
    )

    assert isinstance(script, Script)
    return Path(script.path)


@pytest.mark.parametrize(
    "ruff_command", [["check"], ["format", "--check"]], ids=["check", "format"]
)
def test_generate_revision_when_new_passes_ruff_without_manual_edits(
    ruff_command: list[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Arrange
    backend = tmp_path / "backend"
    revision = _generate_revision(backend, monkeypatch)

    # Act
    result = subprocess.run(  # noqa: S603 - fixed arguments, this interpreter
        [sys.executable, "-m", "ruff", *ruff_command, "--no-cache", str(revision)],
        cwd=backend,
        capture_output=True,
        text=True,
        timeout=60,
    )

    # Assert
    assert "widgets" in revision.read_text(encoding="utf-8")
    assert result.returncode == 0, result.stdout + result.stderr
