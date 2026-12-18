# Cómo contribuir

Gracias por querer mejorar react-fastapi-template. El proyecto lo mantiene una sola persona, el
colaborador del repo, que decide qué se hace, con qué prioridad y cuándo. Esta guía explica cómo
trabajar para que tu contribución se pueda revisar y aceptar sin idas y vueltas.

Al participar aceptas el [Código de conducta](CODE_OF_CONDUCT.md). Si lo que has encontrado es una
vulnerabilidad, **no abras una issue**: sigue la [política de seguridad](SECURITY.md).

## Levantar el entorno

Necesitas **Python 3.12+**, **Node.js 24** (la versión mayor de `frontend/.nvmrc`), **Docker** y
**Docker Compose**. Desde la raíz del repo:

```bash
make setup
```

Crea el `.env` a partir de `.env.example`, el entorno virtual `.venv/`, instala las dependencias de
los dos stacks, engancha los hooks de `pre-commit` y levanta PostgreSQL con las migraciones y los
datos de ejemplo. Es idempotente: se puede relanzar sin miedo.

Para trabajar, tres terminales:

```bash
make dev         # PostgreSQL 16 en Docker, en background
make dev-back    # API en http://localhost:8000/docs
make dev-front   # SPA en http://localhost:3000
```

El detalle, las variantes de `make setup` y las credenciales de desarrollo están en el
[README](README.md#puesta-en-marcha).

## El flujo de trabajo: una issue, una rama, una PR

Todo cambio nace de una issue y termina en una pull request contra `develop` que la cierra.

1. **La issue.** Busca si ya existe una; si no, ábrela con la plantilla de fallo o de mejora. El
   título lleva el prefijo de Conventional Commits y va en español
   (`fix(frontend): la redirección tras el login pierde la ruta`), y el cuerpo tiene tres
   secciones: **Descripción** (qué pasa hoy y por qué es un problema), **Tareas** (pasos concretos
   y comprobables, tests incluidos) y **Criterio de aceptación** (una afirmación que pueda
   comprobar alguien que no ha escrito el código). Antes de ponerte con algo grande, comenta en la
   issue lo que piensas hacer: así no trabajas en algo que no se va a aceptar.
2. **La rama.** Sale de `develop`, nunca de `main`, y se llama `<n>-<titulo-de-la-issue>`. Si
   tienes permiso de escritura en el repo, créala vinculada a la issue:

   ```bash
   gh issue develop <n> --checkout
   ```

   No cambies el nombre que genera: es la convención. Si contribuyes desde un fork, crea en él una
   rama con el mismo formato a partir de `develop`.
3. **Los commits.** Siguen [Conventional Commits](#commits), y cada `git commit` pasa los hooks de
   `pre-commit`.
4. **La pull request.** Va contra `develop` y su descripción lleva `Closes #<n>`. Esa palabra clave
   vincula la PR con la issue: cuando la PR se fusiona, GitHub cierra la issue. GitHub solo lo
   hace con las PR fusionadas en la rama por defecto, y ese es uno de los motivos de que la rama
   por defecto sea `develop`.
5. **La revisión.** El colaborador del repo revisa la PR y, si todo está conforme, la fusiona. La
   fusión y su estrategia son siempre cosa suya, aunque los checks estén en verde.
6. **`main`.** No recibe PR. Solo recibe los lotes que el colaborador del repo integra desde
   `develop`.

## Commits

[Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/) obligatorios, con el
mensaje **en inglés**:

```text
<tipo>(<scope>): <asunto en imperativo, en minúscula y sin punto final> (#<n>)
```

- **Tipos:** `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `ci`.
- **Scope:** el módulo que toca: `backend`, `frontend`, `infra` o `ci`. Se omite si el cambio es
  transversal a todo el monorepo.
- **Referencia a la issue:** al final del asunto, entre paréntesis.

```text
feat(backend): add the item search endpoint (#42)
fix(frontend): keep the requested route after login (#57)
```

Un commit es una unidad que se revisa sola: no mezcles `backend/` y `frontend/`, ni un cambio
funcional con un reformateo general.

## Antes de abrir la pull request

Los hooks de `pre-commit` ya pasan ruff (lint y formato) y mypy en el backend, y ESLint y Prettier
en el frontend. No los saltes con `--no-verify`: CI ejecuta lo mismo y falla igual. Además, pasa
en local:

```bash
make lint                                 # ruff check + mypy --strict, y ESLint
npm --prefix frontend run typecheck       # tsc --noEmit
make test-back                            # pytest con cobertura; falla por debajo del 80 %
npm --prefix frontend run test:coverage   # vitest con cobertura; falla por debajo del 80 %
```

`make test-front` ejecuta los tests del frontend sin medir la cobertura: para comprobar el umbral
hace falta `test:coverage`. Los umbrales viven en `backend/pyproject.toml` y en
`frontend/vite.config.ts`, no en los workflows.

Y comprueba que:

- **Todo código nuevo lleva tests.** El tipado estricto es obligatorio en los dos stacks: mypy
  `--strict` y TypeScript `strict`.
- **La documentación sigue siendo cierta.** Los `README.md`, los ADR de `docs/adr/` y la guía de
  `backend/docs/` se escriben en español; los `CLAUDE.md`, el resto de `docs/` y `.claude/`, en
  inglés. El código y sus comentarios, en inglés, y los textos de la interfaz, en español.
- **No subes secretos.** Ni `.env`, ni tokens, ni URL de bases de datos. Si añades una variable,
  va en `.env.example` con un valor de ejemplo.
- **Si tomas una decisión de arquitectura**, queda escrita en un ADR nuevo de `docs/adr/`.

### Pull requests desde un fork

Los jobs de tests de CI leen su configuración de un secret del repositorio, y GitHub no entrega
los secrets a las PR que vienen de un fork. En tu PR, `test-backend` y `test-frontend` fallarán con
el aviso de que falta el secret `CI_DOTENV`; los dos jobs `lint` no lo necesitan y se ejecutan
igual. Pasa los tests en local y dilo en la descripción de la PR.

## Dependencias

Dependabot propone cada semana las actualizaciones de los tres ecosistemas: pip para el backend,
npm para el frontend y las acciones de GitHub Actions. Abre **una PR por dependencia**, sin
agruparlas, porque las dependencias directas se actualizan de una en una y cada cambio se revisa
(ver [ADR 0010](docs/adr/0010-dependencias-directas-y-paquetes-del-sistema.md)).

Si tu cambio necesita una librería nueva, añádela con la versión fijada en `backend/pyproject.toml`
o en `frontend/package.json` (con su `package-lock.json`) y explica en la PR por qué hace falta.
