"""Unit tests for Argon2PasswordHasher."""

from src.adapters.outbound.security.password_hasher import Argon2PasswordHasher


def test_hash_returns_an_argon2id_hash_different_from_the_plain_password() -> None:
    # Arrange
    sut = Argon2PasswordHasher()

    # Act
    hashed_password = sut.hash("s3cret-password")

    # Assert
    assert hashed_password != "s3cret-password"
    assert hashed_password.startswith("$argon2id$")


def test_verify_with_matching_password_returns_true() -> None:
    # Arrange
    sut = Argon2PasswordHasher()
    hashed_password = sut.hash("s3cret-password")

    # Act
    result = sut.verify("s3cret-password", hashed_password)

    # Assert
    assert result is True


def test_verify_with_wrong_password_returns_false() -> None:
    # Arrange
    sut = Argon2PasswordHasher()
    hashed_password = sut.hash("s3cret-password")

    # Act
    result = sut.verify("wrong-password", hashed_password)

    # Assert
    assert result is False


def test_hash_is_salted_and_therefore_not_deterministic() -> None:
    # Arrange
    sut = Argon2PasswordHasher()

    # Act
    first_hash = sut.hash("same-password")
    second_hash = sut.hash("same-password")

    # Assert
    assert first_hash != second_hash


def test_verify_with_passwords_differing_only_after_byte_72_returns_false() -> None:
    # Arrange — bcrypt truncated at 72 bytes, which made these two interchangeable.
    sut = Argon2PasswordHasher()
    stored_password = "a" * 72 + "first-tail"
    hashed_password = sut.hash(stored_password)

    # Act
    other_tail_matches = sut.verify("a" * 72 + "other-tail", hashed_password)
    truncated_matches = sut.verify("a" * 72, hashed_password)
    same_matches = sut.verify(stored_password, hashed_password)

    # Assert
    assert other_tail_matches is False
    assert truncated_matches is False
    assert same_matches is True


def test_verify_with_a_5000_character_password_does_not_raise() -> None:
    # Arrange
    sut = Argon2PasswordHasher()
    long_password = "x" * 5000
    hashed_password = sut.hash(long_password)

    # Act
    matches = sut.verify(long_password, hashed_password)
    wrong_matches = sut.verify("x" * 4999 + "y", hashed_password)

    # Assert
    assert matches is True
    assert wrong_matches is False


def test_verify_with_a_nul_character_does_not_raise() -> None:
    # Arrange
    sut = Argon2PasswordHasher()
    password_with_nul = "before\x00after"
    hashed_password = sut.hash(password_with_nul)

    # Act
    matches = sut.verify(password_with_nul, hashed_password)
    truncated_matches = sut.verify("before", hashed_password)

    # Assert
    assert matches is True
    assert truncated_matches is False


def test_verify_with_a_lone_surrogate_does_not_raise() -> None:
    # Arrange — a lone UTF-16 surrogate cannot be encoded to UTF-8.
    sut = Argon2PasswordHasher()
    hashed_password = sut.hash("s3cret-password")

    # Act
    result = sut.verify("before\ud800after", hashed_password)

    # Assert
    assert result is False


def test_verify_with_a_legacy_bcrypt_hash_returns_false() -> None:
    # Arrange — a well-formed bcrypt hash: this hasher is Argon2-only.
    sut = Argon2PasswordHasher()
    legacy_hash = "$2b$12$" + "a" * 53

    # Act
    result = sut.verify("s3cret-password", legacy_hash)

    # Assert
    assert result is False


def test_verify_with_an_unrecognised_hash_returns_false() -> None:
    # Arrange
    sut = Argon2PasswordHasher()

    # Act / Assert
    assert sut.verify("s3cret-password", "not-a-hash") is False
    assert sut.verify("s3cret-password", "") is False
