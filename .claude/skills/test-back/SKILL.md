---
name: test-back
description: Writes and runs the backend tests (pytest) in the `backend-tester` agent, which picks the test tier by the hexagonal layer that changed and checks the 80% minimum coverage. Use after implementing or modifying code in backend/, or when the user asks for backend tests.
context: fork
agent: backend-tester
---

# Backend tests

Write and run the backend tests for: $ARGUMENTS

You run in a fresh context and cannot see the conversation, so take your inputs from these places:

- **What to test.** If the arguments above are empty, test the issue of the current branch and its changes.
- **The issue.** Its number is in the arguments, else the numeric prefix of `git branch --show-current`. Read it with `gh issue view <n>` and derive the cases from its acceptance criteria. With no issue, the arguments are the spec.
- **The changes.** `git diff develop...HEAD`, plus `git status` and `git diff` for uncommitted work.

Follow your procedure and return your report: tests per tier, suite result, coverage, and a **Bugs found** block for `fastapi-expert`. When a test fails because of a bug, leave it red and report it; never touch `backend/src/`.
