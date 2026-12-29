# Contributing

Thanks for wanting to improve react-fastapi-template. The project is maintained by a single
person, the repo collaborator, who decides what gets done, with what priority and when. This
guide explains how to work so that your contribution can be reviewed and accepted without back
and forth.

By taking part you accept the [Code of Conduct](CODE_OF_CONDUCT.md). If what you found is a
vulnerability, **do not open an issue**: follow the [security policy](SECURITY.md).

## Languages

The code, its comments and the commit messages are in English, and so are this guide, the
security policy, the code of conduct and the issue and pull request templates, so that anyone can
read them. You can write your issue or pull request in English or in Spanish. The UI copy and the
other human-facing docs (the four `README.md` files, the ADRs in `docs/adr/` and the guide in
`backend/docs/`) are in Spanish.

## Setting up the environment

You need **Python 3.12+**, **Node.js 24** (the major version in `frontend/.nvmrc`), **Docker**
and **Docker Compose**. From the repo root:

```bash
make setup
```

It creates `.env` from `.env.example` and the `.venv/` virtual environment, installs both stacks'
dependencies, hooks up `pre-commit`, and starts PostgreSQL with the migrations and the sample
data. It is idempotent: you can run it again safely.

To work, use three terminals:

```bash
make dev         # PostgreSQL 16 in Docker, in the background
make dev-back    # API at http://localhost:8000/docs
make dev-front   # SPA at http://localhost:3000
```

The details, the `make setup` variants and the development credentials are in the
[README](README.md#puesta-en-marcha) (in Spanish).

## The workflow: one issue, one branch, one PR

Every change starts from an issue and ends in a pull request against `develop` that closes it.

1. **The issue.** Check whether it already exists; if not, open it with the bug report or the
   feature request template. The title carries the Conventional Commits prefix
   (`fix(frontend): the redirect after login loses the requested route`), and the body has three
   sections: **Description** (what happens today and why it is a problem), **Tasks** (concrete,
   verifiable steps, tests included) and **Acceptance criteria** (a statement that someone who
   did not write the code can check). The maintainer's own issues use the same sections in
   Spanish: *Descripción*, *Tareas* and *Criterio de aceptación*. Before starting on something big, comment on the issue
   with what you plan to do, so you do not work on something that will not be accepted.
2. **The branch.** It starts from `develop`, never from `main`, and is named
   `<n>-<issue-title>`. If you have write access to the repo, create it linked to the issue:

   ```bash
   gh issue develop <n> --checkout
   ```

   Do not rename what it generates: that is the convention. If you contribute from a fork, create
   a branch there with the same format, starting from `develop`.
3. **The commits.** They follow [Conventional Commits](#commits), and every `git commit` passes
   the `pre-commit` hooks.
4. **The pull request.** It targets `develop`, and its description carries `Closes #<n>`. That
   keyword links the PR to the issue: when the PR is merged, GitHub closes the issue. GitHub only
   does so for PRs merged into the default branch, which is one reason the default branch is
   `develop`.
5. **The review.** The repo collaborator reviews the PR and, if everything is in order, merges
   it. The merge and its strategy are always their call, however green the checks are.
6. **`main`.** It takes no PRs. It only receives the batches that the repo collaborator merges
   from `develop`.

## Commits

[Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) are mandatory, with the
message **in English**:

```text
<type>(<scope>): <subject in the imperative, lowercase, no trailing period> (#<n>)
```

- **Types:** `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `ci`.
- **Scope:** the module it touches: `backend`, `frontend`, `infra` or `ci`. Leave it out when the
  change cuts across the whole monorepo.
- **Issue reference:** at the end of the subject, in parentheses.

```text
feat(backend): add the item search endpoint (#42)
fix(frontend): keep the requested route after login (#57)
```

A commit is a unit that can be reviewed on its own: do not mix `backend/` and `frontend/`, nor a
functional change with a sweeping reformat.

## Before opening the pull request

The `pre-commit` hooks already run ruff (lint and format) and mypy on the backend, and ESLint and
Prettier on the frontend. Do not skip them with `--no-verify`: CI runs the same checks and fails
the same way. On top of that, run locally:

```bash
make lint                                 # ruff check + mypy --strict, and ESLint
npm --prefix frontend run typecheck       # tsc --noEmit
make test-back                            # pytest with coverage; fails below 80 %
npm --prefix frontend run test:coverage   # vitest with coverage; fails below 80 %
```

`make test-front` runs the frontend tests without measuring coverage: checking the threshold
takes `test:coverage`. The thresholds live in `backend/pyproject.toml` and
`frontend/vite.config.ts`, not in the workflows.

And check that:

- **All new code has tests.** Strict typing is mandatory in both stacks: mypy `--strict` and
  TypeScript `strict`.
- **The documentation is still true**, in the language each file is written in (see
  [Languages](#languages)).
- **You commit no secrets.** No `.env`, tokens or database URLs. A new variable goes into
  `.env.example` with an example value.
- **An architecture decision** is recorded in a new ADR under `docs/adr/`.

### Pull requests from a fork

The CI test jobs read their configuration from a repository secret, and GitHub does not pass
secrets to pull requests that come from a fork. In your PR, `test-backend` and `test-frontend`
will fail saying that the `CI_DOTENV` secret is missing; the two `lint` jobs do not need it and
run anyway. Run the tests locally and say so in the PR description.

## Dependencies

Every week Dependabot proposes the updates for the three ecosystems: pip for the backend, npm for
the frontend and the GitHub Actions actions. It opens **one PR per dependency**, without grouping
them, because direct dependencies are updated one at a time and each change is reviewed (see
[ADR 0010](docs/adr/0010-dependencias-directas-y-paquetes-del-sistema.md), in Spanish). The one
exception is `github/codeql-action`: its three actions are one dependency and only work on the same
version, so they come together in a single PR.

If your change needs a new library, add it with a pinned version to `backend/pyproject.toml` or
to `frontend/package.json` (with its `package-lock.json`), and explain in the PR why it is
needed.
