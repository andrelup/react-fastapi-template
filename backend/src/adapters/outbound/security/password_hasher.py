"""Argon2-based implementation of the `PasswordHasher` port."""

from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError
from pwdlib.hashers.argon2 import Argon2Hasher

_password_hash = PasswordHash((Argon2Hasher(),))


class Argon2PasswordHasher:
    """Implements `PasswordHasher` (see `domain/ports/services.py`) with Argon2id."""

    def hash(self, plain_password: str) -> str:
        return _password_hash.hash(plain_password)

    def verify(self, plain_password: str, hashed_password: str) -> bool:
        try:
            return _password_hash.verify(plain_password, hashed_password)
        except UnknownHashError:
            # A stored hash in a format this hasher does not know (e.g. a legacy
            # bcrypt one) must fail the login with 401, not crash it with a 500.
            return False
