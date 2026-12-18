#!/usr/bin/env bash
# Tests for scripts/check-claude-hygiene.sh: every forbidden pattern planted on
# purpose must fail the check, and the look-alikes that .claude/ legitimately
# holds must pass. Each case runs against its own throwaway directory, with a
# fake repository so no real owner name is written here.
#
#   scripts/check-claude-hygiene.test.sh
set -euo pipefail

check="$(cd "$(dirname "$0")" && pwd)/check-claude-hygiene.sh"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
export GITHUB_REPOSITORY="octo-org/sample-app"
# A made-up project name stands in for the real one, which is never written here.
export HYGIENE_NAME_PATTERN="acme[ _-]?shop"

failures=0
n=0

# run_case EXPECTED NAME CONTENT : writes CONTENT to a fresh tree and checks
# that the gate exits with EXPECTED (0 clean, 1 finding).
run_case() {
  local expected="$1" name="$2" content="$3"
  n=$((n + 1))
  local dir="$work/case-$n"
  mkdir -p "$dir/agents"
  printf '%s\n' "$content" > "$dir/agents/sample.md"
  local actual=0
  "$check" "$dir" > "$work/out-$n" 2>&1 || actual=$?
  if [ "$actual" -eq "$expected" ]; then
    echo "ok   - $name"
  else
    echo "FAIL - $name (expected exit $expected, got $actual)"
    sed 's/^/       /' "$work/out-$n"
    failures=$((failures + 1))
  fi
}

# Must fail: the inherited vocabulary.
run_case 1 "project name, CamelCase" "Extracted from AcmeShop."
run_case 1 "project name, seed domain" "Log in as admin@acmeshop.dev"
run_case 1 "project name, kebab-case" "cd acme-shop"
run_case 1 "role as enum member" "role=UserRole.SELLER"
run_case 1 "role as bare constant" "Both CUSTOMER and ADMIN can read."
# shellcheck disable=SC2016  # literal Markdown, not an expansion
run_case 1 "role in a code span" 'Both roles (`seller` and `customer`)'
run_case 1 "role as email local part" "seller@test.dev"

# Must fail: local paths.
run_case 1 "Linux home path" "Open /home/jdoe/projects/app/.env"
run_case 1 "macOS home path" "Open /Users/jdoe/code/app"
run_case 1 "Windows profile path" 'Open C:\Users\jdoe\code\app'
run_case 1 "Windows profile path, forward slashes" "Open C:/Users/jdoe/code"

# Must fail: personal addresses and fixed repositories.
run_case 1 "personal email address" "Ask jane.doe@gmail.com"
run_case 1 "fixed API repository path" 'R="repos/octo-org/sample-app"'
run_case 1 "fixed API repository of another owner" "gh api repos/someone/fork/issues"
run_case 1 "own repository URL" "See https://github.com/octo-org/sample-app/issues/3"
run_case 1 "own repository via --repo" "gh issue list --repo octo-org/sample-app"
run_case 1 "own owner mentioned" "Ping @octo-org for review"

# Must pass: what .claude/ holds today.
run_case 0 "prose customer in a web guide" "Each bounce could mean a lost customer."
run_case 0 "reserved example domains" "Seed admin@example.com and you@example.org"
run_case 0 "commit trailer address" "Co-Authored-By: Claude <noreply@anthropic.com>"
run_case 0 "version string with @" "load lib@1.0.0.js from the CDN"
run_case 0 "gh api placeholders" "R='repos/{owner}/{repo}'"
# shellcheck disable=SC2016  # literal shell text, not an expansion
run_case 0 "shell-built API path" 'gh api "$R/issues/9/sub_issues"'
run_case 0 "third-party GitHub link" "like [lib](https://github.com/someone/lib)"
run_case 0 "path placeholder" "Clone it under /home/<user>/code"
run_case 0 "npm scoped package" "conditionally load @oddbird/popover-polyfill"

echo
if [ "$failures" -ne 0 ]; then
  echo "$failures of $n cases failed"
  exit 1
fi
echo "all $n cases passed"
