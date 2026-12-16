"""API tests for the /auth endpoints, using httpx.AsyncClient against the real app.

Each test runs inside a transaction rolled back by the `async_client`
fixture's underlying `db_session`, so no data is left behind.
"""

from dataclasses import replace

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from src.adapters.outbound.persistence.user_repository import SqlAlchemyUserRepository
from src.domain.models.user import User, UserRole


async def test_register_creates_a_user(async_client: AsyncClient) -> None:
    # Arrange
    payload = {
        "email": "register-success@example.com",
        "name": "New User",
        "password": "s3cret123",
        "role": "viewer",
    }

    # Act
    response = await async_client.post("/auth/register", json=payload)

    # Assert
    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    assert body["data"]["email"] == "register-success@example.com"
    assert body["data"]["role"] == "viewer"
    assert "id" in body["data"]


async def test_register_honours_a_client_supplied_role(async_client: AsyncClient) -> None:
    """The template lets the caller pick the role; tightening that is the adopter's call."""
    # Arrange
    payload = {
        "email": "client-role@example.com",
        "name": "Self-Appointed Admin",
        "password": "s3cret123",
        "role": "admin",
    }

    # Act
    response = await async_client.post("/auth/register", json=payload)

    # Assert
    assert response.status_code == 201
    assert response.json()["data"]["role"] == "admin"


async def test_register_with_duplicate_email_returns_409(async_client: AsyncClient) -> None:
    # Arrange
    payload = {
        "email": "duplicate@example.com",
        "name": "First User",
        "password": "s3cret123",
        "role": "viewer",
    }
    await async_client.post("/auth/register", json=payload)

    # Act
    response = await async_client.post("/auth/register", json=payload)

    # Assert
    assert response.status_code == 409
    body = response.json()
    assert body["success"] is False
    assert body["error"] is not None


async def test_register_with_invalid_payload_returns_422(async_client: AsyncClient) -> None:
    # Arrange
    payload = {"email": "not-an-email", "name": "", "password": "short"}

    # Act
    response = await async_client.post("/auth/register", json=payload)

    # Assert
    assert response.status_code == 422


async def test_register_with_short_password_returns_error_naming_the_field(
    async_client: AsyncClient,
) -> None:
    # Arrange — everything valid except a password under the 8-char minimum.
    payload = {
        "email": "short-password@example.com",
        "name": "Short Password",
        "password": "s3cret",
        "role": "viewer",
    }

    # Act
    response = await async_client.post("/auth/register", json=payload)

    # Assert
    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert body["data"] is None
    assert body["error"] is not None
    assert "password" in body["error"]


async def test_register_with_multiple_invalid_fields_names_all_of_them(
    async_client: AsyncClient,
) -> None:
    # Arrange — both name and password fail validation.
    payload = {
        "email": "multi-field@example.com",
        "name": "",
        "password": "short",
        "role": "viewer",
    }

    # Act
    response = await async_client.post("/auth/register", json=payload)

    # Assert
    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    errors = body["error"].split("; ")
    assert len(errors) == 2
    assert any("name" in error for error in errors)
    assert any("password" in error for error in errors)


async def test_register_with_short_password_never_leaks_it_in_the_response(
    async_client: AsyncClient,
) -> None:
    # Arrange — a distinctive plaintext password that must never be echoed back.
    plaintext_password = "t0p-s3cr3t-but-t00-sh0rt"  # noqa: S105 — test fixture, not a real secret.
    payload = {
        "email": "leaky-password@example.com",
        "name": "Leaky Password",
        "password": plaintext_password[:6],
        "role": "viewer",
    }

    # Act
    response = await async_client.post("/auth/register", json=payload)

    # Assert — the plaintext password must never appear anywhere in the response body.
    assert response.status_code == 422
    raw_body = response.text
    assert payload["password"] not in raw_body


async def test_login_with_valid_credentials_returns_a_token(async_client: AsyncClient) -> None:
    # Arrange
    await async_client.post(
        "/auth/register",
        json={
            "email": "login-success@example.com",
            "name": "Login User",
            "password": "s3cret123",
            "role": "editor",
        },
    )

    # Act
    response = await async_client.post(
        "/auth/login",
        json={"email": "login-success@example.com", "password": "s3cret123"},
    )

    # Assert
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["token_type"] == "bearer"
    assert body["data"]["access_token"]
    assert body["data"]["user"]["email"] == "login-success@example.com"


async def test_login_with_wrong_password_returns_401(async_client: AsyncClient) -> None:
    # Arrange
    await async_client.post(
        "/auth/register",
        json={
            "email": "login-wrong-pw@example.com",
            "name": "Login User",
            "password": "s3cret123",
            "role": "viewer",
        },
    )

    # Act
    response = await async_client.post(
        "/auth/login",
        json={"email": "login-wrong-pw@example.com", "password": "wrong-password"},
    )

    # Assert
    assert response.status_code == 401
    body = response.json()
    assert body["success"] is False


async def test_login_with_unknown_email_returns_401(async_client: AsyncClient) -> None:
    # Act
    response = await async_client.post(
        "/auth/login",
        json={"email": "ghost@example.com", "password": "whatever123"},
    )

    # Assert
    assert response.status_code == 401


async def test_login_with_malformed_email_is_indistinguishable_from_wrong_password(
    async_client: AsyncClient,
) -> None:
    # Arrange — a malformed email fails Pydantic validation before reaching the
    # domain service, while a wrong password fails inside the domain service.
    # Both must produce the exact same response so an attacker cannot use the
    # 422-vs-401 status code (or the message) as an oracle.
    malformed_payload = {"email": "not-an-email", "password": "whatever123"}
    wrong_password_payload = {"email": "ghost@example.com", "password": "whatever123"}

    # Act
    malformed_response = await async_client.post("/auth/login", json=malformed_payload)
    wrong_password_response = await async_client.post("/auth/login", json=wrong_password_payload)

    # Assert — byte-identical status code and body.
    assert malformed_response.status_code == 401
    assert wrong_password_response.status_code == 401
    assert malformed_response.text == wrong_password_response.text
    body = malformed_response.json()
    assert body["success"] is False
    assert body["data"] is None
    assert body["error"] == "Invalid email or password"


async def test_get_me_with_valid_token_returns_the_user(async_client: AsyncClient) -> None:
    # Arrange
    await async_client.post(
        "/auth/register",
        json={
            "email": "me-success@example.com",
            "name": "Me User",
            "password": "s3cret123",
            "role": "viewer",
        },
    )
    login_response = await async_client.post(
        "/auth/login",
        json={"email": "me-success@example.com", "password": "s3cret123"},
    )
    access_token = login_response.json()["data"]["access_token"]

    # Act
    response = await async_client.get(
        "/auth/me", headers={"Authorization": f"Bearer {access_token}"}
    )

    # Assert
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["email"] == "me-success@example.com"


async def test_get_me_after_role_change_in_db_returns_new_role(
    async_client: AsyncClient, db_session: AsyncSession
) -> None:
    # Arrange — issue a token while the user is admin, then demote the role in the DB.
    email = "me-role-change@example.com"
    await async_client.post(
        "/auth/register",
        json={
            "email": email,
            "name": "Role Change User",
            "password": "s3cret123",
            "role": "admin",
        },
    )
    login_response = await async_client.post(
        "/auth/login",
        json={"email": email, "password": "s3cret123"},
    )
    access_token = login_response.json()["data"]["access_token"]

    user_repository = SqlAlchemyUserRepository(db_session)
    user = await user_repository.find_by_email(email)
    assert user is not None
    await user_repository.save(replace(user, role=UserRole.VIEWER))

    # Act — reuse the exact same token without logging in again.
    response = await async_client.get(
        "/auth/me", headers={"Authorization": f"Bearer {access_token}"}
    )

    # Assert
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["email"] == email
    assert body["data"]["role"] == "viewer"


async def test_get_me_without_token_returns_401(async_client: AsyncClient) -> None:
    # Act
    response = await async_client.get("/auth/me")

    # Assert
    assert response.status_code == 401
    body = response.json()
    assert body["success"] is False


async def test_get_me_with_invalid_token_returns_401(async_client: AsyncClient) -> None:
    # Act
    response = await async_client.get("/auth/me", headers={"Authorization": "Bearer garbage-token"})

    # Assert
    assert response.status_code == 401


async def test_register_login_and_get_me_work_together_with_a_long_password(
    async_client: AsyncClient,
) -> None:
    # Arrange — a password past the old 72-byte bcrypt limit.
    email = "long-password-flow@example.com"
    password = "p" * 100
    await async_client.post(
        "/auth/register",
        json={"email": email, "name": "Long Password", "password": password, "role": "viewer"},
    )

    # Act
    login_response = await async_client.post(
        "/auth/login", json={"email": email, "password": password}
    )
    access_token = login_response.json()["data"]["access_token"]
    me_response = await async_client.get(
        "/auth/me", headers={"Authorization": f"Bearer {access_token}"}
    )

    # Assert
    assert login_response.status_code == 200
    assert me_response.status_code == 200
    assert me_response.json()["data"]["email"] == email


async def test_login_with_a_password_differing_only_after_byte_72_returns_401(
    async_client: AsyncClient,
) -> None:
    # Arrange
    email = "tail-differs@example.com"
    register_response = await async_client.post(
        "/auth/register",
        json={
            "email": email,
            "name": "Tail Differs",
            "password": "a" * 72 + "first-tail",
            "role": "viewer",
        },
    )
    assert register_response.status_code == 201

    # Act
    response = await async_client.post(
        "/auth/login", json={"email": email, "password": "a" * 72 + "other-tail"}
    )

    # Assert
    assert response.status_code == 401


@pytest.mark.parametrize(
    "password_json",
    ['"' + "x" * 5000 + '"', '"before\\u0000after"', '"before\\ud800after"'],
    ids=["5000-characters", "nul-character", "lone-surrogate"],
)
async def test_login_with_a_pathological_password_returns_same_401_for_any_email(
    async_client: AsyncClient, password_json: str
) -> None:
    # Arrange — the password goes out as a raw JSON string literal, because a lone
    # surrogate (`\ud800`) cannot be encoded to UTF-8 by httpx's `json=`.
    email = "pathological-password@example.com"
    register_response = await async_client.post(
        "/auth/register",
        json={"email": email, "name": "Pathological", "password": "s3cret123", "role": "viewer"},
    )
    assert register_response.status_code == 201
    headers = {"Content-Type": "application/json"}

    # Act
    existing_email_response = await async_client.post(
        "/auth/login",
        content=f'{{"email": "{email}", "password": {password_json}}}'.encode(),
        headers=headers,
    )
    unknown_email_response = await async_client.post(
        "/auth/login",
        content=f'{{"email": "no-such-user@example.com", "password": {password_json}}}'.encode(),
        headers=headers,
    )

    # Assert
    assert existing_email_response.status_code == 401
    assert unknown_email_response.status_code == 401
    assert existing_email_response.text == unknown_email_response.text
    assert existing_email_response.json()["error"] == "Invalid email or password"


async def test_login_with_a_user_whose_stored_hash_is_bcrypt_returns_401(
    async_client: AsyncClient, db_session: AsyncSession
) -> None:
    # Arrange — a legacy account created before the move to Argon2.
    email = "legacy-bcrypt@example.com"
    await SqlAlchemyUserRepository(db_session).save(
        User(
            email=email,
            name="Legacy User",
            role=UserRole.VIEWER,
            hashed_password="$2b$12$" + "a" * 53,
        )
    )

    # Act
    response = await async_client.post(
        "/auth/login", json={"email": email, "password": "s3cret123"}
    )

    # Assert
    assert response.status_code == 401
    assert response.json()["error"] == "Invalid email or password"
