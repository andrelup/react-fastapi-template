<!--
La PR va contra `develop`, nunca contra `main`.
Título en Conventional Commits y en inglés: feat(backend): add the item search endpoint (#42)
-->

<!-- El número de la issue. Sin esta línea, la issue no se cierra al fusionar la PR. -->

Closes #

## Qué cambia

<!-- Qué hace la PR y por qué, en pocas líneas. No repitas el diff. -->

## Qué revisar

<!-- Decisiones discutibles, riesgos, partes donde conviene mirar con calma. -->

## Cómo probarlo

<!-- Pasos para comprobar el cambio a mano, si hacen falta además de los tests. -->

## Checklist

- [ ] La rama sale de `develop` y la PR va contra `develop`
- [ ] Los commits siguen Conventional Commits, en inglés y con el scope del módulo
- [ ] Los hooks de `pre-commit` pasan, sin `--no-verify`
- [ ] `make lint` y `npm --prefix frontend run typecheck` pasan
- [ ] `make test-back` y `npm --prefix frontend run test:coverage` pasan, con la cobertura por encima del 80 %
- [ ] El código nuevo tiene tests
- [ ] La documentación afectada está al día (README, `docs/`, ADR si hay una decisión de arquitectura)
- [ ] No se sube ningún secreto ni ningún `.env`
