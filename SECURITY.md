# Security policy

## Supported versions

react-fastapi-template is a template and publishes no releases. Security fixes land in `develop`
and, with the next batch, in `main`:

| Branch    | Receives fixes |
|-----------|----------------|
| `develop` | Yes            |
| `main`    | Yes, with the next batch from `develop` |

A project created with *Use this template* receives nothing automatically: GitHub does not keep
copies in sync with the template. If your project started from an earlier version, apply the fix
yourself from the published advisory.

## Reporting a vulnerability

**Do not disclose it in an issue, a pull request or anywhere else in public.**

Report it privately from this repository's *Security* tab, with *Report a vulnerability*. Only
the reporter and the repository administrators can see the report. There is no other contact
channel.

If you can, include:

- The affected component (backend, frontend, Docker images, `docker-compose.yml`, GitHub Actions
  workflows…) and the branch or commit where you found it.
- Steps to reproduce it, or a minimal proof of concept.
- What an attacker can achieve: read another user's data, escalate their role, run code…
- A fix or a mitigation, if you know one.

## What happens next

The project is maintained by a single person in their spare time, so **there are no guaranteed
response times**. The usual course is:

1. Confirm that the report was received and whether it reproduces.
2. Prepare the fix privately, inside the security advisory itself.
3. Publish the fix in `develop` and then the advisory, crediting the reporter if they wish.

## What is not a vulnerability

The template documents in `README.md`, section «Uso en producción», what **every project must do
before going live**. These are known decisions, not flaws, and need no report:

- The open registration: `POST /auth/register` accepts whatever role it is sent (see
  [ADR 0003](./docs/adr/0003-roles-y-registro-abierto.md)).
- The example secrets in `.env.example`, which are public.
- No login rate limiting, and no security headers or HTTPS in the images.
- The PostgreSQL port published by the compose file, and `/docs` and `/openapi.json` being public.
- The known passwords of the accounts created by `make seed`, which is for development only.

Vulnerabilities in a third-party dependency (FastAPI, React…) should be reported to that
project. Report them here only if the template uses it in a way that makes it exploitable, or
pins an affected version that already has a fix.
