#!/usr/bin/env bash
# Turns a fresh copy of the template into a project of its own.
#
#   scripts/init-template.sh --name mi-proyecto       renames the project
#   scripts/init-template.sh --no-example             removes the sample catalogue
#   scripts/init-template.sh --name mi-proyecto --no-example
#
# --name rewrites the template's names with real values (there are no
# placeholders: the template runs and passes its tests as it is). --no-example
# runs the procedure of docs/the-example-domain.md: it deletes the sample's
# files, applies scripts/init-template/no-example.patch to the template files
# that name it, and adds the alembic revision that drops its tables.
#
# Each part runs once. Every check happens before the first change, so a run
# that fails leaves the tree as it found it, and a part that was already done
# is reported instead of being applied twice. The tree must be clean: the way
# back from either part is `git checkout`/`git reset`, not this script.
#
# Plain bash plus git and perl, which macOS, Linux and Git for Windows ship.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ASSETS="scripts/init-template"
PATCH="$ASSETS/no-example.patch"
REVISION_FILE="e7b4c2a9f1d3_drop_example_catalogue.py"

# The template's own names, split in two so that renaming the tree never finds
# them in this file: the script has to keep recognising them, and the renamed
# tree has to be free of them.
ORIGINAL_NAME="react-fastapi""-template"
ORIGINAL_BACKEND="fastapi""-template"
ORIGINAL_FRONTEND="react""-template"

# A name valid at once as an npm package, a Python distribution, a compose
# project, a container name and a PostgreSQL database.
NAME_PATTERN='^[a-z][a-z0-9]*(-[a-z0-9]+)*$'
NAME_MAX_LENGTH=40

# What --no-example deletes. The template files it edits instead are in the
# patch. Keep both in step with docs/the-example-domain.md.
EXAMPLE_PATHS=(
  backend/src/domain/models/example
  backend/src/domain/ports/example
  backend/src/domain/services/example
  backend/src/adapters/outbound/persistence/example
  backend/src/adapters/inbound/api/example
  backend/src/adapters/inbound/schemas/example
  backend/tests/unit/test_item_service.py
  backend/tests/unit/test_collection_service.py
  backend/tests/unit/test_example_orm_metadata.py
  backend/tests/unit/test_tag_service.py
  backend/tests/unit/test_seed_guard.py
  backend/tests/api/test_item_endpoints.py
  backend/tests/api/test_collection_endpoints.py
  backend/tests/api/test_tag_endpoints.py
  backend/tests/integration/test_item_repository.py
  backend/tests/integration/test_collection_repository.py
  backend/tests/integration/test_tag_repository.py
  backend/tests/integration/test_optimistic_locking.py
  backend/tests/fakes/fake_collection_repository.py
  backend/seed.py
  backend/seed_example.py
  .claude/agents/db-seeder.md
  frontend/src/features/example
  frontend/src/app/pages/ItemsPage.tsx
  frontend/src/app/pages/ItemsPage.test.tsx
  frontend/src/app/pages/ItemDetailPage.tsx
  frontend/src/app/pages/ItemFormPage.tsx
  frontend/src/app/pages/CollectionsPage.tsx
  frontend/src/app/pages/CollectionDetailPage.tsx
  frontend/src/app/pages/CollectionFormPage.tsx
  frontend/src/lib/paths.ts
  frontend/src/lib/paths.test.ts
)

usage() {
  cat <<'EOF'
Uso: scripts/init-template.sh [--name NOMBRE] [--no-example]

  --name NOMBRE   renombra el proyecto: paquetes, imagenes, contenedores, base
                  de datos, APP_NAME y documentacion. NOMBRE en minusculas,
                  con letras, cifras y guiones (p. ej. mi-proyecto)
  --no-example    quita el catalogo de ejemplo (items, colecciones, etiquetas)
                  y el seed, y anade la migracion que tira sus tablas
  -h, --help      muestra esta ayuda

Hace falta al menos una de las dos opciones. Cada una se aplica una sola vez,
sobre un arbol sin cambios pendientes.
EOF
}

fail() {
  printf '\nERROR: %s\n' "$1" >&2
  exit 1
}

info() {
  printf '  %s\n' "$1"
}

warnings=()
warn() {
  printf '  AVISO: %s\n' "$1"
  warnings+=("$1")
}

# --------------------------------------------------------------------------
# Arguments
# --------------------------------------------------------------------------

new_name=""
rename=false
remove_example=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --name)
      [[ $# -ge 2 ]] || fail "--name necesita un valor, p. ej. --name mi-proyecto"
      new_name="$2"
      rename=true
      shift 2
      ;;
    --name=*)
      new_name="${1#--name=}"
      rename=true
      shift
      ;;
    --no-example)
      remove_example=true
      shift
      ;;
    -h | --help)
      usage
      exit 0
      ;;
    *)
      usage >&2
      fail "opcion desconocida: $1"
      ;;
  esac
done

if ! $rename && ! $remove_example; then
  usage >&2
  fail "indica --name, --no-example o las dos"
fi

# --------------------------------------------------------------------------
# Checks: all of them run before the first change
# --------------------------------------------------------------------------

cd "$ROOT"

command -v git > /dev/null || fail "no se encuentra git en el PATH"
command -v perl > /dev/null || fail "no se encuentra perl en el PATH"
git rev-parse --is-inside-work-tree > /dev/null 2>&1 \
  || fail "$ROOT no es un repositorio git. El script trabaja sobre un clon, para que git pueda deshacerlo."

if [[ -n "$(git status --porcelain)" ]]; then
  fail "hay cambios sin confirmar. Confirmalos o descartalos antes: si algo sale mal, la vuelta atras es 'git checkout', y solo funciona sobre un arbol limpio."
fi

compose_name="$(sed -n 's/^name: *//p' infra/docker-compose.yml)"

if $rename; then
  [[ "$new_name" =~ $NAME_PATTERN ]] \
    || fail "nombre no valido: '$new_name'. Usa minusculas, cifras y guiones, empezando por una letra y sin guiones al principio, al final ni seguidos (p. ej. mi-proyecto)."
  [[ ${#new_name} -le $NAME_MAX_LENGTH ]] \
    || fail "nombre demasiado largo: ${#new_name} caracteres, el maximo es $NAME_MAX_LENGTH."
  for original in "$ORIGINAL_NAME" "$ORIGINAL_BACKEND" "$ORIGINAL_FRONTEND"; do
    [[ "$new_name" != *"$original"* ]] \
      || fail "el nombre nuevo no puede contener '$original', que es uno de los nombres de la plantilla."
  done
  [[ "$compose_name" == "$ORIGINAL_NAME" ]] \
    || fail "el proyecto ya se renombro: infra/docker-compose.yml se llama '$compose_name'. --name solo se aplica una vez."
fi

if $remove_example; then
  [[ -d backend/src/domain/services/example ]] \
    || fail "el ejemplo ya no esta: falta backend/src/domain/services/example. --no-example solo se aplica una vez."
  missing=()
  for path in "${EXAMPLE_PATHS[@]}"; do
    [[ -e "$path" ]] || missing+=("$path")
  done
  [[ ${#missing[@]} -eq 0 ]] \
    || fail "el ejemplo esta a medio quitar, faltan: ${missing[*]}. Restaura el arbol con git o termina a mano con docs/the-example-domain.md."
  [[ -f "$PATCH" && -f "$ASSETS/$REVISION_FILE" ]] \
    || fail "faltan $PATCH o $ASSETS/$REVISION_FILE, que --no-example necesita."
  git apply --check "$PATCH" 2> /dev/null \
    || fail "$PATCH no se aplica: alguno de los ficheros que edita ha cambiado desde que se escribio. No se ha tocado nada. Detalle: git apply --check $PATCH"
fi

# --------------------------------------------------------------------------
# --no-example
# --------------------------------------------------------------------------

venv_python() {
  if [[ -x .venv/bin/python ]]; then
    echo "$ROOT/.venv/bin/python"
  elif [[ -x .venv/Scripts/python.exe ]]; then
    echo "$ROOT/.venv/Scripts/python.exe"
  fi
}

migrate_database() {
  local python
  python="$(venv_python)"
  if [[ -z "$python" || ! -f .env ]]; then
    warn "no hay .venv o .env: la migracion que tira las tablas del ejemplo esta escrita pero sin aplicar. Lanza 'make migrate' cuando tengas el entorno."
    return
  fi
  info "aplicando la migracion (alembic upgrade head)"
  if (cd backend && "$python" -m alembic upgrade head > /dev/null 2>&1); then
    info "base de datos al dia: sin las tablas del ejemplo ni las cuentas sembradas"
  else
    warn "la base de datos no responde: la migracion que tira las tablas del ejemplo esta escrita pero sin aplicar. Lanza 'make migrate' cuando la base este levantada."
  fi
}

if $remove_example; then
  printf '\nQuitando el dominio de ejemplo\n'
  rm -rf -- "${EXAMPLE_PATHS[@]}"
  info "borrados ${#EXAMPLE_PATHS[@]} ficheros y carpetas del ejemplo"
  git apply "$PATCH"
  info "editados los ficheros de la plantilla que lo nombraban"
  cp "$ASSETS/$REVISION_FILE" "backend/alembic/versions/$REVISION_FILE"
  info "anadida la migracion backend/alembic/versions/$REVISION_FILE"
  # The patch and the revision have done their job, and the next run of
  # --no-example is refused anyway.
  rm -f -- "$PATCH" "$ASSETS/$REVISION_FILE"
  rmdir "$ASSETS" 2> /dev/null || true
  migrate_database
fi

# --------------------------------------------------------------------------
# --name
# --------------------------------------------------------------------------

if $rename; then
  printf '\nRenombrando el proyecto a %s\n' "$new_name"
  # The more specific rules go first: the prose that names the backend or the
  # frontend by their package name reads as the project's name, and what is
  # left of those names is an identifier (package, image, container) that
  # needs its own suffix so the two stay distinct.
  files=()
  while IFS= read -r -d '' file; do
    files+=("$file")
  done < <(git grep -l -I -z -F -e "$ORIGINAL_NAME" -e "$ORIGINAL_BACKEND" -e "$ORIGINAL_FRONTEND")
  NEW_NAME="$new_name" ORIG="$ORIGINAL_NAME" ORIG_BACK="$ORIGINAL_BACKEND" ORIG_FRONT="$ORIGINAL_FRONTEND" \
    perl -pi -e '
      BEGIN { ($n, $o, $b, $f) = @ENV{qw(NEW_NAME ORIG ORIG_BACK ORIG_FRONT)} }
      s/\Q$o\E/$n/g;
      s/\Q$b\E( API| [Bb]ackend)/$n$1/g;
      s/\Q$f\E( [Ff]rontend)/$n$1/g;
      s/\Q$b\E/$n-backend/g;
      s/\Q$f\E/$n-frontend/g;
    ' "${files[@]}"
  info "reescritos ${#files[@]} ficheros"
  left="$(git grep -l -I -F -e "$ORIGINAL_NAME" -e "$ORIGINAL_BACKEND" -e "$ORIGINAL_FRONTEND" || true)"
  [[ -z "$left" ]] || fail "quedan apariciones del nombre original en: $left"
  if [[ -f .env ]]; then
    warn "tu .env no esta versionado y no se ha tocado: cambia a mano APP_NAME y DB_NAME si quieres los nombres nuevos (los de .env.example ya lo estan)."
  fi
fi

# --------------------------------------------------------------------------
# Summary
# --------------------------------------------------------------------------

printf '\nHecho. Revisa los cambios con git status y git diff, y comprueba que todo sigue en verde:\n'
printf '  make lint && make test\n'
printf 'Despues, confirmalos. Para deshacerlo todo antes de confirmar: git reset --hard && git clean -fd\n'
if [[ ${#warnings[@]} -gt 0 ]]; then
  printf '\nAvisos:\n'
  for message in "${warnings[@]}"; do
    printf '  - %s\n' "$message"
  done
fi
