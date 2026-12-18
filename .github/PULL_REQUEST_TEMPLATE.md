<!--
The PR targets `develop`, never `main`.
Title in Conventional Commits, in English: feat(backend): add the item search endpoint (#42)
-->

<!-- The issue number. Without this line, the issue is not closed when the PR is merged. -->

Closes #

## What changes

<!-- What the PR does and why, in a few lines. Do not restate the diff. -->

## What to review

<!-- Debatable decisions, risks, parts that deserve a careful look. -->

## How to test it

<!-- Steps to check the change by hand, if the tests are not enough. -->

## Checklist

- [ ] The branch starts from `develop` and the PR targets `develop`
- [ ] The commits follow Conventional Commits, in English and with the module scope
- [ ] The `pre-commit` hooks pass, without `--no-verify`
- [ ] `make lint` and `npm --prefix frontend run typecheck` pass
- [ ] `make test-back` and `npm --prefix frontend run test:coverage` pass, with coverage above 80 %
- [ ] New code has tests
- [ ] The affected documentation is up to date (README, `docs/`, an ADR for an architecture decision)
- [ ] No secret and no `.env` is committed
