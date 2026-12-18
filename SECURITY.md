# Política de seguridad

## Versiones con soporte

react-fastapi-template es una plantilla y no publica versiones. Las correcciones de seguridad
entran en `develop` y, con el siguiente lote, en `main`:

| Rama      | Recibe correcciones |
|-----------|---------------------|
| `develop` | Sí                  |
| `main`    | Sí, con el siguiente lote desde `develop` |

Un proyecto creado con *Use this template* no recibe nada de forma automática: GitHub no
sincroniza las copias con la plantilla. Si tu proyecto parte de una versión anterior, aplica la
corrección tú mismo a partir del aviso publicado.

## Cómo avisar de una vulnerabilidad

**No la publiques en una issue, en una pull request ni en ningún otro sitio público.**

Avísala en privado desde la pestaña *Security* de este repositorio, con *Report a
vulnerability*. El aviso solo lo ven quien lo envía y los administradores del repositorio. No
hay ningún otro canal de contacto.

Incluye, si puedes:

- Qué componente afecta (backend, frontend, imágenes Docker, `docker-compose.yml`, workflows de
  GitHub Actions…) y la rama o el commit en el que lo has visto.
- Los pasos para reproducirlo o una prueba de concepto mínima.
- Qué puede conseguir un atacante: leer datos de otro usuario, escalar de rol, ejecutar
  código…
- Si conoces una corrección o una forma de mitigarlo.

## Qué pasa después

El proyecto lo mantiene una sola persona en su tiempo libre, así que **no hay plazos
garantizados**. Lo habitual es:

1. Confirmar que se ha recibido el aviso y si se reproduce.
2. Preparar la corrección en privado, en el propio aviso de seguridad.
3. Publicar la corrección en `develop` y, después, el aviso de seguridad, con el crédito a quien
   lo envió si así lo quiere.

## Qué no se considera una vulnerabilidad

La plantilla documenta en el `README.md`, apartado «Uso en producción», lo que **tiene que hacer
cada proyecto antes de publicar**. Son decisiones conocidas, no fallos, y no hace falta avisar de
ellas:

- El registro abierto: `POST /auth/register` acepta el rol que le mandan (ver
  [ADR 0003](./docs/adr/0003-roles-y-registro-abierto.md)).
- Los secretos de ejemplo de `.env.example`, que son públicos.
- Que no haya límite de intentos en el login, ni cabeceras de seguridad ni HTTPS en las
  imágenes.
- El puerto de PostgreSQL publicado por el compose y `/docs` y `/openapi.json` públicos.
- Las contraseñas conocidas de las cuentas que crea `make seed`, que solo es para desarrollo.

Las vulnerabilidades de una dependencia de terceros (FastAPI, React…) se avisan a ese proyecto.
Avisa aquí solo si la plantilla la usa de una forma que la hace explotable, o si fija una versión
afectada que ya tiene corrección.
