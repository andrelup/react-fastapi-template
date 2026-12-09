# Backend — Hexagonal Architecture (Ports & Adapters)

The react-fastapi-template API is built on **Hexagonal Architecture**. This is not a stylistic preference: it is
the single most important constraint of the backend, and **every change must respect it**. A PR
that breaks the dependency rule is rejected regardless of how well it works.

This document describes the architecture **as implemented today**. Companion documents:
[database access](./backend-database-sqlalchemy.md), [code style](./backend-code-style.md),
[testing](./backend-testing.md).

---

## 1. The core idea

The business logic sits in the centre and knows nothing about the outside world. Everything
external — HTTP, PostgreSQL, JWT, bcrypt — is an **adapter** plugged into a **port** that the
domain declares.

```
                    ┌────────────────────────────┐
   HTTP request ──▶ │  inbound adapters          │
                    │  routers · schemas · auth  │
                    └──────────────┬─────────────┘
                                   │ calls
                    ┌──────────────▼─────────────┐
                    │  DOMAIN                    │
                    │  models · ports · services │   ← knows nothing else
                    └──────────────┬─────────────┘
                                   │ depends on ports (Protocol)
                    ┌──────────────▼─────────────┐
                    │  outbound adapters         │
                    │  persistence · security    │
                    └──────────────┬─────────────┘
                                   │
                              PostgreSQL, JWT, bcrypt
```

**Imports always point inwards.** The domain is the only layer with no imports from anywhere else
in the project.

---

## 2. Directory layout

```
backend/src/
├── main.py                          App factory: exception handlers, CORS, routers
│
├── config/
│   ├── settings.py                  Pydantic BaseSettings — env vars, database_url property
│   ├── logging.py                   configure_logging(): structlog + stdlib bridge
│   └── container.py                 THE ONLY module that imports both domain and adapters
│
├── domain/                          ── THE CORE — no external dependency whatsoever
│   ├── exceptions.py                DomainError + UnauthorizedError, ForbiddenError,
│   │                                DuplicateEmailError, InvalidCredentialsError
│   ├── models/                      Plain dataclasses: user.py
│   ├── ports/
│   │   ├── repositories.py          Protocol: UserRepository
│   │   └── services.py              Protocol: PasswordHasher, TokenService
│   └── services/                    Use cases: auth_service
│
└── adapters/
    ├── inbound/                     How the world calls the domain
    │   ├── api/                     auth_router, health_router
    │   ├── schemas/                 Pydantic request/response models + ApiResponse envelope
    │   └── middleware/
    │       ├── auth.py              get_current_user dependency (HTTP Bearer → AuthService)
    │       ├── logging.py           RequestLoggingMiddleware (request_id, duration_ms)
    │       └── error_handler.py     DomainError → HTTP status mapping
    │
    └── outbound/                    How the domain reaches the world
        ├── persistence/             Base + UserORM, session factory, user_repository
        │   └── example/             The removable sample domain (see the-example-domain.md)
        └── security/                BcryptPasswordHasher, JwtTokenService
```

That is the whole tree as it stands today. The template ships the authentication slice end to end;
everything belonging to the removable sample lives under an `example/` folder per layer, and goes
away with it — see [the example domain](./the-example-domain.md).

Snippets below name a `Review` entity. It does not exist in this repository: it illustrates the
**shape** a slice takes, so that the rules hold whether or not the sample is still present.

`adapters/outbound/` holds only `persistence/` and `security/`. Nothing else is reserved or stubbed
there: add a package when you add the adapter that fills it, never before.

---

## 3. The rules

### Rule 1 — The domain imports nothing external

Inside `src/domain/` the only permitted imports are the standard library (`dataclasses`, `typing`,
`enum`, `datetime`…) and other `src.domain.*` modules.

**Forbidden inside `domain/`:** `fastapi`, `sqlalchemy`, `pydantic`, `jose`, `passlib`, `httpx`,
and any `src.adapters.*` import.

This is currently true with zero violations. Verify your change with:

```bash
grep -rE "fastapi|sqlalchemy|pydantic|jose|passlib|src\.adapters" backend/src/domain/
```

The command must print nothing.

### Rule 2 — Ports are `typing.Protocol`, not ABC

Ports declare what the domain needs, in the domain's own vocabulary. Adapters satisfy them
**structurally** — no adapter inherits from a port.

The only port implemented today is `UserRepository`, and it is exactly this small:

```python
from typing import Protocol

from src.domain.models.user import User


class UserRepository(Protocol):
    async def find_by_id(self, user_id: int) -> User | None: ...
    async def find_by_email(self, email: str) -> User | None: ...
    async def save(self, user: User) -> User: ...
```

A catalogue port grows a few more methods, but the shape is the same — one method per thing a use
case actually does:

```python
class ReviewRepository(Protocol):
    async def find_by_id(self, review_id: int) -> Review | None: ...
    async def find_all(self, skip: int, limit: int) -> list[Review]: ...
    async def count(self) -> int: ...
    async def search(self, query: str, skip: int, limit: int) -> list[Review]: ...
    async def count_search(self, query: str) -> int: ...
    async def save(self, review: Review) -> Review: ...
    async def delete(self, review_id: int) -> None: ...
```

A port declares **only the methods the use cases actually need**. Do not add a method "for later".

### Rule 3 — Three separate representations of the same concept

Never let one class serve two layers:

| Layer | Representation | Example file |
|---|---|---|
| Domain | plain `@dataclass` | `domain/models/user.py` |
| Persistence | SQLAlchemy 2.0 `Mapped[...]` model | `adapters/outbound/persistence/sqlalchemy_models.py`, `adapters/outbound/persistence/example/<entity>.py` |
| API | Pydantic schema | `adapters/inbound/schemas/auth_schemas.py` |

Mirroring `ReviewORM`, the domain side of that entity looks like this — a dataclass that knows
nothing about SQLAlchemy:

```python
@dataclass
class Review:
    name: str
    slug: str
    owner_id: int
    description: str | None = None
    category: str | None = None
    label_names: list[str] = field(default_factory=list)
    id: int | None = None
    version: int = 1
```

`User` is `@dataclass(frozen=True, slots=True)` because nothing mutates it. A model whose service
modifies fields before saving — anything carrying a `version`, such as `Review` — has to be mutable.
Follow that criterion for new models: **immutable unless a use case genuinely mutates it**.

The three representations differ on purpose — an `ReviewCreate` schema has no `owner_id` (it is
derived from the JWT), while an `ReviewResponse` exposes `version` for optimistic-lock
round-tripping.

Conversion between domain and ORM is done by explicit hand-written helpers in each repository
(`_to_domain`, `_apply_fields`). See [backend-database-sqlalchemy.md](./backend-database-sqlalchemy.md).

### Rule 4 — Business logic lives in domain services, never in routers

A router validates input, calls a service, and wraps the result. That is all. Authorization rules
(editor vs viewer, ownership) are **domain rules** and live in the services:

```python
class ReviewService:
    def __init__(self, review_repository: ReviewRepository) -> None:
        self._review_repository = review_repository

    async def update(self, review_id: int, changes: Review, current_user: User) -> Review:
        existing = await self._get_or_raise(review_id)
        self._ensure_owner(existing, current_user)   # raises ForbiddenError
        self._validate(changes)                      # raises ReviewValidationError
        ...
```

`AuthService` is declared as a `@dataclass` holding its three ports; a service taking a single port
reads better with an explicit `__init__`, as above. Both are constructor injection — pick either
style, but inject **ports**, never concrete adapters.

### Rule 5 — Domain code raises domain exceptions, never `HTTPException`

`domain/exceptions.py` defines `DomainError` and its subclasses. The domain never knows an HTTP
status code exists. The translation happens in one place,
`adapters/inbound/middleware/error_handler.py`:

```python
_STATUS_CODES: dict[type[DomainError], int] = {
    UnauthorizedError: 401,
    InvalidCredentialsError: 401,
    ForbiddenError: 403,
    DuplicateEmailError: 409,
}
```

An unmapped `DomainError` subclass falls through to `_DEFAULT_STATUS_CODE = 500` and is logged with
a stack trace, because reaching it means someone added an exception and forgot this dict. A
catalogue slice adds its own entries the same way — `ReviewNotFoundError: 404`,
`ReviewValidationError: 422`.

The same module also handles infrastructure failures that must not leak as a 500:
`IntegrityError` → 409 (unique-constraint race), `StaleDataError` → 409 (optimistic-lock
conflict), `RequestValidationError` → 422 — with a deliberate exception: a 422 on `/auth/login` is
collapsed into a generic 401 so the endpoint cannot be used to probe which emails exist.

**When you add a domain exception, you must add its entry to `_STATUS_CODES`.**

### Rule 6 — `config/container.py` is the only place that knows both sides

It is the composition root. Nothing else may import a concrete adapter into a router or a service.

```python
def get_user_repository(session: AsyncSession = Depends(get_db_session)) -> UserRepository:
    """Provide the SQLAlchemy-backed `UserRepository` implementation."""
    return SqlAlchemyUserRepository(session)
```

The return annotation is the **port**, not the adapter: that is what stops a router from ever
naming a concrete class. A catalogue slice adds a `get_review_service` here in the same shape.

Stateless adapters are cached singletons; per-request adapters are rebuilt from the session
dependency:

```python
@lru_cache
def get_token_service() -> TokenService:
    return JwtTokenService(
        secret_key=settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
        expires_minutes=settings.jwt_access_token_expires_minutes,
    )
```

---

## 4. The inbound side in practice

Two template routers: `auth_router` under the `/auth` prefix with the `auth` tag, and the health
router with no prefix. A resource router adds its own under `/reviews`, and its search endpoint is
`GET /reviews/search` inside that same `review_router.py` — a search endpoint belongs to its
resource's router, never to a separate search router.

**Specific routes are declared before parametrised ones, always.** Starlette matches in declaration
order and `/{review_id}` happily accepts the literal string `search`. Declare the parametrised route
first and every search request lands in the wrong handler, fails the path parameter's `int`
coercion, and comes back as a 422 about a parameter the client never sent. Nothing warns you; the
tests just go red somewhere confusing.

**One schema per operation, never one schema with optional fields.** That shape is what quietly
makes a version field optional on update, and with it the optimistic lock becomes opt-in. Create,
update, read and any sub-resource payload are separate classes:

- **create** accepts no owner — it is derived from the JWT, and accepting one would let any writer
  publish as somebody else — and no version
- **update** carries a **mandatory** `version`, so a client that does not round-trip it cannot build
  a valid request at all
- **read** exposes `version`, so the client has something to round-trip

When one endpoint needs more than the others — the related rows a detail view shows — give it its
own response schema inheriting from the base one, rather than widening the shared one. Widening puts
a field on every list row that only one caller reads, and forces every existing client and test
double to grow it.

Endpoints receive everything through `Annotated[..., Depends(...)]`:

```python
@router.put("/{review_id}", responses=error_responses(401, 403, 404, 409, 422))
async def update_item(
    review_id: int,
    payload: ReviewUpdate,
    review_service: Annotated[ReviewService, Depends(get_review_service)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ApiResponse[ReviewResponse]:
    review = await review_service.update(review_id, _to_domain(payload), current_user)
    return ApiResponse(success=True, data=_to_response(review), error=None)
```

**Authentication** is `get_current_user` in `middleware/auth.py`: it resolves the HTTP Bearer
credentials and delegates to `AuthService.get_current_user(token)`, raising `UnauthorizedError`
when there are none. It answers *who* the caller is — never *what they may do*. Role and ownership
checks belong to the domain services.

**Registration is open on purpose — do not harden it.** `/auth/register` is public and passes the
request's `role` straight through, so any caller can create an `admin`. That is where the template
deliberately stops: the roles here simulate the mechanism, and the real policy (pin every signup to
VIEWER, seed a root admin, invitations, an external IdP) belongs to the project built on top —
there is no generic answer, and picking one here would only be something to undo. The reasoning is
in `docs/adr/0003-roles-y-registro-abierto.md`, and `test_register_honours_a_client_supplied_role`
pins the behaviour. Flag the gap if it matters to the task; never close it on your own initiative.

**Every response uses the envelope** `ApiResponse[T]` from `schemas/common.py`:

```json
{ "success": true,  "data": { }, "error": null }
{ "success": false, "data": null, "error": "Review 42 not found" }
```

Document the failure modes with the `error_responses(*status_codes)` helper so Swagger shows the
real error shapes.

---

## 5. Configuration

`config/settings.py` holds a single Pydantic `Settings` instance reading the repo-root `.env`
(database host/port/name/credentials, JWT secret and algorithm, token lifetime, CORS origins, log
level, environment). It exposes a computed `database_url` that builds the `postgresql+asyncpg://`
DSN with the password URL-quoted.

Rules: never hardcode a value that belongs in `.env`, never read `os.environ` outside
`settings.py`, and add every new variable to `.env.example`.

`main.py` builds the app in this order: `FastAPI(...)` → `register_exception_handlers(app)` →
CORS middleware → `include_router` for each router. There is no lifespan hook today.

---

## 6. Recipe — adding a use case end to end

**This is the canonical backend order.** [adding-a-feature.md](./adding-a-feature.md) covers what
spans both stacks — the API contract, the authorization shape, the cross-layer traps — and points
here for the backend half rather than repeating it.

Follow this order. It goes from the inside out, which is exactly the order the dependency rule
implies. Example: adding reviews.

1. **`domain/models/review.py`** — the dataclass, with `id: int | None = None` last.
2. **`domain/exceptions.py`** — `ReviewNotFoundError(DomainError)` and any other failure the use
   case can express.
3. **`domain/ports/repositories.py`** — `class ReviewRepository(Protocol)` with only the methods
   the service needs.
4. **`domain/services/review_service.py`** — the use case. Takes the port(s) in the constructor,
   enforces the business and authorization rules, raises domain exceptions.
5. **`adapters/outbound/persistence/sqlalchemy_models.py`** — `ReviewORM(Base)` with its columns,
   constraints and indexes. If the entity belongs to a removable sample rather than to the project
   itself, it goes in its own module under `persistence/example/` and gets re-exported from that
   package's `__init__.py`.
6. **Alembic migration** — `alembic revision --autogenerate -m "create reviews table"`, review the
   generated SQL, then `alembic upgrade head`.
7. **`adapters/outbound/persistence/review_repository.py`** — `SqlAlchemyReviewRepository` plus its
   `_to_domain` / `_apply_fields` helpers. No inheritance from the Protocol.
8. **`adapters/inbound/schemas/review_schemas.py`** — `ReviewCreate`, `ReviewUpdate`,
   `ReviewResponse`, `ReviewListResponse`.
9. **`config/container.py`** — `get_review_service` wiring the service to the concrete repository.
10. **`adapters/inbound/api/review_router.py`** — the thin router, `ApiResponse[T]` returns,
    `error_responses(...)` documentation.
11. **`adapters/inbound/middleware/error_handler.py`** — map the new exceptions to status codes.
12. **`src/main.py`** — `include_router(review_router)`.
13. **Tests** — a unit test of the service against a fake port, an integration test of the
    repository against the test database, and an API test of the endpoints. See
    [backend-testing.md](./backend-testing.md). They are written by `backend-tester` from the
    issue's acceptance criteria (the hand-off says where they land), not by the agent that built steps 1–12 (see
    [adding-a-feature.md](./adding-a-feature.md), «Who writes what»).

---

## 7. What NOT to do

- Do not import `fastapi`, `sqlalchemy`, `pydantic`, `jose` or `passlib` inside `domain/`.
- Do not import `src.adapters` from `src.domain`, in any form, including inside a function body or
  a `TYPE_CHECKING` block.
- Do not raise `HTTPException` outside the inbound adapters.
- Do not put business or authorization rules in a router or in the auth middleware.
- Do not reuse a Pydantic schema as a domain model, or an ORM model as an API response.
- Do not instantiate a concrete adapter anywhere except `config/container.py`.
- Do not make an adapter inherit from a port Protocol.
- Do not add a port method that no use case calls.
- Do not use `print()` — the project forbids it; log instead.
- Do not write raw SQL — go through the repository, see
  [backend-database-sqlalchemy.md](./backend-database-sqlalchemy.md).
