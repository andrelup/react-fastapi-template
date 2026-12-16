"""Unit tests for JwtTokenService."""

import base64
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from src.adapters.outbound.security.jwt_token_service import JwtTokenService
from src.domain.exceptions import UnauthorizedError

# HS256 keys under 32 bytes make PyJWT emit InsecureKeyLengthWarning. Repetition keeps
# gitleaks from taking a long literal for a real key.
SECRET = "test-secret-" * 3
OTHER_SECRET = "other-secret-" * 3


def make_service(expires_minutes: int = 60) -> JwtTokenService:
    return JwtTokenService(secret_key=SECRET, algorithm="HS256", expires_minutes=expires_minutes)


def test_create_access_token_returns_a_token_decodable_with_the_same_secret() -> None:
    # Arrange
    sut = make_service()

    # Act
    token = sut.create_access_token("user@example.com")
    payload = jwt.decode(token, SECRET, algorithms=["HS256"])

    # Assert
    assert payload["sub"] == "user@example.com"


def test_create_access_token_payload_contains_only_sub_and_exp() -> None:
    # Arrange
    sut = make_service()

    # Act
    token = sut.create_access_token("user@example.com")
    payload = jwt.decode(token, SECRET, algorithms=["HS256"])

    # Assert — roles stay in the database, never in the JWT claims.
    assert set(payload.keys()) == {"sub", "exp"}


def test_decode_token_returns_the_original_subject() -> None:
    # Arrange
    sut = make_service()
    token = sut.create_access_token("user@example.com")

    # Act
    subject = sut.decode_token(token)

    # Assert
    assert subject == "user@example.com"


def test_decode_token_with_garbage_token_raises_unauthorized_error() -> None:
    # Arrange
    sut = make_service()

    # Act / Assert
    with pytest.raises(UnauthorizedError):
        sut.decode_token("not-a-real-token")


def test_decode_token_with_wrong_secret_raises_unauthorized_error() -> None:
    # Arrange
    issuer = make_service()
    verifier = JwtTokenService(secret_key=OTHER_SECRET, algorithm="HS256", expires_minutes=60)
    token = issuer.create_access_token("user@example.com")

    # Act / Assert
    with pytest.raises(UnauthorizedError):
        verifier.decode_token(token)


def test_decode_token_with_expired_token_raises_unauthorized_error() -> None:
    # Arrange
    sut = make_service()
    expired_payload = {"sub": "user@example.com", "exp": datetime.now(UTC) - timedelta(minutes=1)}
    expired_token = jwt.encode(expired_payload, SECRET, algorithm="HS256")

    # Act / Assert
    with pytest.raises(UnauthorizedError):
        sut.decode_token(expired_token)


def test_create_access_token_header_declares_the_pinned_algorithm() -> None:
    # Arrange
    sut = make_service()

    # Act
    header = jwt.get_unverified_header(sut.create_access_token("user@example.com"))

    # Assert
    assert header["alg"] == "HS256"


def test_decode_token_signed_with_another_algorithm_raises_unauthorized_error() -> None:
    # Arrange — right secret, wrong algorithm: the verifier must pin HS256.
    long_secret = SECRET * 3  # HS512 wants a 64-byte key to stay warning-free.
    sut = JwtTokenService(secret_key=long_secret, algorithm="HS256", expires_minutes=60)
    payload = {"sub": "user@example.com", "exp": datetime.now(UTC) + timedelta(minutes=5)}
    token = jwt.encode(payload, long_secret, algorithm="HS512")

    # Act / Assert
    with pytest.raises(UnauthorizedError):
        sut.decode_token(token)


def test_decode_token_with_alg_none_raises_unauthorized_error() -> None:
    # Arrange — an unsigned token claiming `alg: none`.
    sut = make_service()
    payload = {"sub": "user@example.com", "exp": datetime.now(UTC) + timedelta(minutes=5)}
    unsigned_token = jwt.encode(payload, key="", algorithm="none")

    # Act / Assert
    with pytest.raises(UnauthorizedError):
        sut.decode_token(unsigned_token)


def test_decode_token_with_tampered_payload_raises_unauthorized_error() -> None:
    # Arrange — keep the original signature, swap the payload for another subject.
    sut = make_service()
    header, _, signature = sut.create_access_token("user@example.com").split(".")
    forged_payload = (
        base64.urlsafe_b64encode(b'{"sub":"admin@example.com","exp":9999999999}')
        .rstrip(b"=")
        .decode()
    )
    forged_token = f"{header}.{forged_payload}.{signature}"

    # Act / Assert
    with pytest.raises(UnauthorizedError):
        sut.decode_token(forged_token)


def test_decode_token_without_subject_raises_unauthorized_error() -> None:
    # Arrange
    sut = make_service()
    payload_without_subject = {"exp": datetime.now(UTC) + timedelta(minutes=5)}
    token = jwt.encode(payload_without_subject, SECRET, algorithm="HS256")

    # Act / Assert
    with pytest.raises(UnauthorizedError):
        sut.decode_token(token)
