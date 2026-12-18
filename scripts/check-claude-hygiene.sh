#!/usr/bin/env bash
# Fails when the agent layer (.claude/ by default) carries something that
# belongs to one person or to the project the template was extracted from.
#
#   scripts/check-claude-hygiene.sh [DIR]
#
# Checks, all on the scanned tree only:
#   1. Inherited vocabulary: the original project's name, in any case and
#      spacing (overridable with HYGIENE_NAME_PATTERN, which the tests use),
#      and its roles written as identifiers (SELLER, CUSTOMER, `seller`,
#      `customer`, seller@…). Plain English prose ("a lost customer") passes:
#      the third-party web guides use it.
#   2. Absolute local paths: /home/<user>/, /Users/<user>/, C:\Users\…
#   3. Email addresses outside the reserved example domains (RFC 2606) and
#      noreply@anthropic.com, which the commit trailer needs.
#   4. Hardcoded repositories: `repos/<owner>/<repo>`, `--repo <owner>/<repo>`
#      and github.com/<owner>/<repo>, where the owner is the repository the
#      check runs in. Third-party links (github.com/<someone-else>/…) pass.
#      The repository comes from GITHUB_REPOSITORY (set in Actions), else from
#      the `origin` remote; when neither resolves, the owner check is skipped
#      with a warning, and the generic `repos/<owner>/<repo>` check still runs.
#
# Exit status: 0 when clean, 1 on any finding, 2 on a usage error.
set -euo pipefail

dir="${1:-.claude}"
if [ ! -d "$dir" ]; then
  echo "check-claude-hygiene: '$dir' is not a directory" >&2
  exit 2
fi

status=0

# report LABEL GREP-ARGS... : prints every match and marks the run as failed.
report() {
  local label="$1"
  shift
  local hits
  hits="$(grep -rnI "$@" -- "$dir" || true)"
  if [ -n "$hits" ]; then
    echo "::error::${label}"
    echo "$hits"
    echo
    status=1
  fi
}

# 1. Inherited vocabulary.
name_pattern="${HYGIENE_NAME_PATTERN:-book[ _-]?shelf}"
report "Original project name found" -i -E "$name_pattern"
# shellcheck disable=SC2016  # the backticks are literal: Markdown code spans
report "Original roles written as identifiers (seller/customer) found" -E \
  '\b(SELLER|CUSTOMER)S?\b|`(seller|customer)s?`|\b(seller|customer)@|UserRole\.(seller|customer)'

# 2. Absolute local paths. Placeholders such as /home/<user>/ do not match.
report "Absolute local path found" -E \
  '/home/[A-Za-z0-9_][A-Za-z0-9_.-]*/|/Users/[A-Za-z0-9_][A-Za-z0-9_.-]*/|[A-Za-z]:[\\/]+Users[\\/]+[A-Za-z0-9_]'

# 3. Email addresses. The domain must start with a letter, so version strings
#    such as lib@1.0.0.js are not taken for addresses.
emails="$(grep -rnoIE '[A-Za-z0-9._%+-]+@[A-Za-z][A-Za-z0-9-]*(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}' -- "$dir" \
  | grep -viE ':[^:]*@(example\.(com|org|net)|[a-z0-9-]+\.example)$|:noreply@anthropic\.com$' || true)"
if [ -n "$emails" ]; then
  echo "::error::Email address outside the example domains found"
  echo "$emails"
  echo
  status=1
fi

# 4. Hardcoded repositories. Any literal `repos/<owner>/<repo>` is one: the
#    API path must come from the working copy (gh repo view), never be fixed.
report "Hardcoded GitHub API repository path found" -E \
  '\brepos/[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+'

repository="${GITHUB_REPOSITORY:-}"
if [ -z "$repository" ]; then
  remote="$(git remote get-url origin 2>/dev/null || true)"
  repository="$(printf '%s' "$remote" | sed -E 's#/+$##; s#\.git$##' \
    | sed -nE 's#^.*github\.com[:/]+([^/]+/[^/]+)$#\1#p')"
fi
if [ -n "$repository" ]; then
  owner="${repository%%/*}"
  # Owner names hold only letters, digits and hyphens: safe inside a regex.
  report "This repository's owner ($owner) found in a repository reference" -i -E \
    "(github\.com[:/]+|--repo[ =]+|-R[ =]+|@)${owner}\b"
else
  echo "::warning::Could not resolve the repository (no GITHUB_REPOSITORY, no github.com origin): owner check skipped"
fi

if [ "$status" -eq 0 ]; then
  echo "check-claude-hygiene: $dir is clean"
fi
exit "$status"
