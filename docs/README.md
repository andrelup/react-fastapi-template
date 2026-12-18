# react-fastapi-template — Development Documentation

Reference documentation for working on this codebase. It describes the architecture **as it is
implemented today** and the rules that new code must follow, derived from a detailed reading of the
existing source rather than from intentions.

Read the document for the layer you are about to touch **before** writing code.

## Both stacks

| Document | Read it when |
|---|---|
| [Adding a Feature End to End](./adding-a-feature.md) | Adding a whole domain slice, backend and frontend. What spans both stacks: the order the two halves are built in, the API contract where they meet, the four authorization shapes, and the traps that only appear when a change crosses a layer. Each stack's own order is in its architecture document. |
| [The Example Domain](./the-example-domain.md) | Working on the sample catalogue, or removing it. The `example/`-per-layer convention, the one-way dependency it rests on, and the step-by-step deletion procedure. |

The template's permanent core is the architecture and the styles and design. Auth is core too,
outside the `example/` folders, but only as a starting point: each project closes the open
registration and may swap the login for an external identity provider such as Keycloak
([ADR 0003](./adr/0003-roles-y-registro-abierto.md)). The sample
catalogue and the navigation entries that point at it are a replaceable example, kept in an
`example/` folder per layer. The dependency runs example → core, never the reverse; the few core files
that wire the sample in are listed in the removal procedure of the example-domain document.

The architecture decisions behind it are numbered ADRs, written in Spanish, in
[`adr/`](./adr/README.md):
[why hexagonal](./adr/0004-por-que-hexagonal.md),
[why `Protocol` and not ABC](./adr/0005-por-que-protocol-y-no-abc.md),
[why the `ApiResponse` envelope](./adr/0006-por-que-el-envelope-apiresponse.md).
Every new decision gets the next number there.

## Frontend — `frontend/`

| Document | Read it when |
|---|---|
| [Frontend Architecture](./frontend-architecture.md) | Adding a feature, a route, or any call to the backend. Layer rules, routing, data access, state, and a step-by-step recipe for a new feature. |
| [UI Components and Design Rules](./frontend-ui-components.md) | Building any screen. The component catalogue, design tokens, colour and typography policy, responsive and accessibility rules. |
| [Code Style](./frontend-code-style.md) | Always. ESLint, Prettier and the strict TypeScript settings, and what they forbid. |
| [Testing](./frontend-testing.md) | Every change. Vitest + React Testing Library conventions and copy-paste templates. |

The live component catalogue is the app itself, at the route **`/components-ui`**.

## Backend — `backend/`

| Document | Read it when |
|---|---|
| [Hexagonal Architecture](./backend-hexagonal-architecture.md) | **Always, before any backend change.** The dependency rule, ports and adapters, domain models, error handling, and the end-to-end recipe for a new use case. |
| [Database Access with SQLAlchemy](./backend-database-sqlalchemy.md) | Reading or writing data. ORM models, sessions and transactions, query patterns, migrations. |
| [Code Style](./backend-code-style.md) | Always. Ruff rule families and mypy strict, and what they demand. |
| [Testing](./backend-testing.md) | Every change. The three test tiers, fixtures, fakes and templates. |
| [Logging](./backend-logging.md) | Adding any log line, or touching the logging config or the request middleware. The structlog pipeline, `request_id` correlation through contextvars, and the rules a log line must follow. |

## Ground rules that apply to both stacks

- **Code in English.** Documentation splits by audience: Spanish for what humans read (the four
  `README.md` files, the ADRs in `adr/` and the guide in `backend/docs/`), English for what agents
  read (`CLAUDE.md`, the rest of this `docs/` tree, `.claude/`). UI copy is in Spanish.
- **Types are mandatory**: mypy strict in the backend, TypeScript strict in the frontend.
- **Everything is tested.** Project minimum coverage: 80 %.
- **Conventional Commits** with a module scope: `feat(backend): …`, `fix(frontend): …`.
- **One branch per issue**, branched from `develop` (the default branch), PR against
  `develop`, linked to the issue with a closing keyword. `main` only receives the batches merged
  from `develop`.
- Never commit without the pre-commit hooks passing; never commit a secret.
- `backend/` and `frontend/` are independent projects joined by a REST API — they never import each
  other.

See the root `CLAUDE.md` and the per-stack `backend/CLAUDE.md` and `frontend/CLAUDE.md` for the
agent-facing summaries of the same rules.
