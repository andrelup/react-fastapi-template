# The Example Domain, and How to Delete It

The repository ships a worked sample — a small catalogue of items, the collections that group them
and the tags that label them — so that the template arrives with real code, real tests and a green
CI rather than an empty skeleton. It is there to be read, copied and then **deleted**.

This document is the one place allowed to depend on that sample existing. Every other document in
`docs/` describes patterns that outlive it; if you find one narrating the catalogue, that is a bug
in the document.

## The convention

Everything belonging to the sample rather than to the template lives in an `example/` folder
**inside its own layer**, never in one folder cutting across layers. The layer structure is the
architecture; `example/` is only a removability marker inside it.

```
backend/src/domain/models/example/
backend/src/domain/ports/example/
backend/src/domain/services/example/
backend/src/adapters/outbound/persistence/example/
backend/src/adapters/inbound/api/example/
backend/src/adapters/inbound/schemas/example/
frontend/src/features/example/
```

The dependency runs **example → template, never the reverse**. That is the rule the whole
arrangement rests on, and it is why the sample's `items` table points at `users` with a bare foreign
key and no `relationship()`: the moment the template's `UserORM` referenced the sample, the folder
would stop being deletable on its own.

Every time you are tempted to reference example code from template code, you are adding a step to
the procedure below.

## Where the convention does not reach

Two categories sit outside the `example/` folders and have to be handled by name. Both are
deliberate, not oversights, but they are the part a mechanical `rm -rf` misses.

**The tests.** `backend/tests/` is organised by tier, not by ownership, so the sample's tests are
named after its entities instead of living under an `example/` folder:

```
backend/tests/unit/test_item_service.py
backend/tests/unit/test_collection_service.py
backend/tests/unit/test_example_orm_metadata.py
backend/tests/unit/test_tag_service.py
backend/tests/api/test_item_endpoints.py
backend/tests/api/test_collection_endpoints.py
backend/tests/api/test_tag_endpoints.py
backend/tests/integration/test_item_repository.py
backend/tests/integration/test_collection_repository.py
backend/tests/integration/test_tag_repository.py
backend/tests/integration/test_optimistic_locking.py
backend/tests/fakes/fake_collection_repository.py
backend/tests/unit/test_seed_guard.py
```

The last one tests `seed.py`, which is sample data too.

**The template files that reference the sample.** A handful of template modules name the example on
purpose — router registrations, a couple of providers, the navigation entries in `navigation.ts`.
They are edited, not deleted, and they are enumerated in the procedure. `frontend/src/lib/paths.ts`,
with the `catalog` / `mine` rules of `useNavEntryActive.ts`, is sample code that lives outside any
`example/` folder.

## Deleting it

`scripts/init-template.sh --no-example` does all of this in one go; see [The script](#the-script)
below for how it maps onto the steps. Done by hand, in this order. The steps that delete or update
tests are done by `backend-tester` / `frontend-tester`; the rest, by the implementing agents.

**Backend — delete**

1. `rm -rf` each of the six backend `example/` directories listed above.
2. Delete the thirteen test files listed above. `backend/tests/fakes/` is then empty except for its
   `__init__.py`; leave the package, it is where the next fake with two consumers goes.
3. `rm backend/seed.py backend/seed_example.py`. Both halves of the seed go, the fixed accounts
   included: they are sample data too. Steps 18-21 unwire them.

**Backend — edit**

4. `backend/alembic/env.py` — delete the marked import:
   `from src.adapters.outbound.persistence import example  # noqa: F401`, which carries the comment
   saying so.
5. `backend/alembic/versions/` — add a revision that drops the sample's five tables, and leave
   `d5d3e24a6992` and `a3f1c9b2d7e4` untouched. It is already written:
   `scripts/init-template/e7b4c2a9f1d3_drop_example_catalogue.py`, with a fixed id and
   `down_revision = "a3f1c9b2d7e4"`; copy it into `backend/alembic/versions/`. Do not autogenerate
   it: autogenerate needs the database up and mints a different id on every run. Its `upgrade()`
   drops `item_collections`, `item_tags`, `items`, `tags` and `collections` with their indexes,
   then deletes the seeded accounts (every `users` row on `example.com`); its `downgrade()`
   recreates the five tables, empty, and not the accounts. That restores the schema, not the code:
   the way back from these steps is `git checkout`, not `alembic downgrade`. Editing
   `d5d3e24a6992` instead would leave a clean schema to whoever clones from scratch, but strand the
   five tables in every database that had already been migrated.
6. `backend/src/main.py` — drop `include_router(item_router)`, `include_router(collection_router)`
   and `include_router(tag_router)`, and their imports.
7. `backend/src/config/container.py` — drop the six providers: `get_item_repository`,
   `get_collection_repository`, `get_tag_repository`, `get_item_service`, `get_collection_service`
   and `get_tag_service`.
8. `backend/src/domain/exceptions.py` — drop `ItemNotFoundError`, `CollectionNotFoundError` and
   `DuplicateCollectionNameError`. `Tag` adds none of its own: `POST /tags` is idempotent by
   construction, so it has no conflict path to raise one for.
9. `backend/src/adapters/inbound/middleware/error_handler.py` — drop those three entries from
   `_STATUS_CODES`. Leaving them behind is an import error, not a silent one, so this step announces
   itself.

**Frontend — delete**

10. `rm -rf frontend/src/features/example/`.
11. Delete the example pages under `frontend/src/app/pages/`: `ItemsPage.tsx`, `ItemDetailPage.tsx`,
    `ItemFormPage.tsx`, `CollectionsPage.tsx`, `CollectionDetailPage.tsx` and
    `CollectionFormPage.tsx`, and `ItemsPage.test.tsx` beside them.

**Frontend — edit**

12. `frontend/src/app/router.tsx` — drop the `/items*` and `/colecciones*` route objects (list,
    detail, `/items/nuevo`, `/items/:id/editar`, `/colecciones/nueva`, `/colecciones/:id/editar`)
    and their `lazy()` imports.
13. `frontend/src/components/layout/navigation.ts` — the one navigation config that the `Sidebar`,
    the `MobileTabBar` and the account panel render from. Drop the `catalog` entry (which is also
    the mobile «Catálogo» tab), the whole `collections` group («Ver colecciones», «Colecciones
    destacadas») and the `my-items` entry of the `account` group, plus the imports and icons they
    leave unused. The `Sidebar` and the mobile surfaces need no edit of their own.
14. `frontend/src/components/layout/useNavEntryActive.ts` — remove the `catalog` and `mine` rules,
    which only exist for the two entries that share `/items`. They are the only values of the
    `active` union (`NavActiveRule`) in `navigation.ts`, so the type and the `active` field go with
    them and the hook is left with its final `matchPath` line.
15. `frontend/src/app/pages/HomePage.tsx` — drop the «Explorar catálogo» link. The rest of the
    page is template: the session's name, email and role, and the link to `/components-ui`.
16. Update the tests that assert on what was removed: `navigation.test.ts` (which also imports
    `MY_ITEMS_PATH`), `Sidebar.test.tsx`, `MobileTabBar.test.tsx`, `MobileAccountDrawer.test.tsx`,
    `useNavEntryActive.test.tsx` and `HomePage.test.tsx`. In `navigation-parity.test.tsx` lower the
    two sanity thresholds (`toBeGreaterThanOrEqual(5)` links and `(3)` inactive entries in the
    `Sidebar`): without the sample the `Sidebar` keeps 2 links (Inicio, Componentes UI) and 2
    inactive entries (Mensajes, Ajustes; «Editar perfil» is panel-only).
17. Delete `frontend/src/lib/paths.ts` and `paths.test.ts` (`ITEMS_PATH`, `MY_ITEMS_PATH`,
    `isMineView`), last, because four files import it: `ItemsPage.tsx` (deleted in step 11),
    `navigation.ts` (step 13), `useNavEntryActive.ts` (step 14) and `navigation.test.ts`
    (step 16).

**Seed — unwire**

18. `Makefile` — drop the `seed` target, its `.PHONY` entry and its `help` line, and the mentions of
    the seed in the comments of `test` and `test-e2e`.
19. `scripts/setup.py` — `migrate_and_seed()` is left running the migrations alone; drop the
    `--no-seed` option and the mentions of the seed. `make setup` calls `seed.py`, so it fails
    without this step.
20. `backend/pyproject.toml` — drop `faker` from the dev extra and `seed.py` from
    `[tool.coverage.run] omit`. Delete `.claude/agents/db-seeder.md`, whose only job is that file,
    and its entries in the root `CLAUDE.md` and the root `README.md`, and drop `make seed` from the prose that mentions it
    (`git grep -n "make seed"`), the «Credenciales de desarrollo» section of the root `README.md`
    included.
21. `frontend/e2e/tests/auth.spec.ts` — it logs in as `viewer@example.com`, a seeded account. Make
    it register the account it logs in with, or delete it with the sample.

Then `make lint && make test` must pass, and the backend must still start with auth and health
alone. `make lint` and `make test` do not run the E2E specs, so step 21 does not announce itself.

A database that was already migrated and seeded moves forward with `make migrate`, which runs the
revision of step 5: the sample's tables and the seeded accounts go, and the `users` table and the
accounts registered by hand stay (unless they are on `example.com`). After that the first user is
created through registration. The form always creates a `viewer`; any other role is passed
to `POST /auth/register` until the project closes it
(`docs/adr/0003-roles-y-registro-abierto.md`).

## The script

`scripts/init-template.sh --no-example` runs the steps above from three pieces, and they have to
move with this document:

- **What it deletes** (steps 1-3, 10, 11, 17, the agent of step 20) is the `EXAMPLE_PATHS` list at
  the top of the script.
- **What it edits** (steps 4, 6-9, 12-16, 18-21) is one unified diff,
  `scripts/init-template/no-example.patch`, applied with `git apply`. It holds the template files
  only, never the deleted ones.
- **The revision of step 5** is `scripts/init-template/e7b4c2a9f1d3_drop_example_catalogue.py`,
  which the script copies into `backend/alembic/versions/` and then applies with
  `alembic upgrade head` if `.venv`, `.env` and the database are there. If they are not, it leaves
  the file in place and warns that `make migrate` is still to run.

Every check runs before the first change, the patch included (`git apply --check`), so a run that
cannot finish leaves the tree untouched. The script refuses a tree with uncommitted changes, and a
second run: the way back is `git checkout`. Once it has run, it deletes the patch and the revision
template, which have nothing left to apply to.

**When you change a template file the patch edits**, the patch can stop applying, and the script
says so and stops. Regenerate it from a copy of the repository: delete the `EXAMPLE_PATHS` there and
commit, make the edits of the steps above by hand until `make lint && make test` pass, and save
`git add -N . && git diff -U1` over `scripts/init-template/no-example.patch` (`add -N` makes the
diff include new files, such as the e2e page object). The
same goes for a new reference from the template to the sample: it is a new hunk in the patch, or a
new path in `EXAMPLE_PATHS`, and a new line in this document.

What it leaves alone: the documents that describe the sample, this one included, and the
`CLAUDE.md` trees that list its folders. They are prose about a removed sample, not code that breaks.

## One thing that looks like a step and is not

**`frontend/src/lib/api-client.test.ts` mentions `/items`.** It is template code, and the path is an
arbitrary URL string used to exercise the HTTP client. It is not a dependency on the sample, and it
must not be deleted — but a sweep that greps for `items` will flag it, so it is listed here to save
the next person the investigation.

## The cost, and keeping it that way

Twenty-one steps, four of them only to unwire the seed. That number is the budget. If adding to the
sample would push it higher, the sample is reaching into the template and the reach is the thing to
fix — not the procedure.
