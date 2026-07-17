# docs/

Capturas de la visualización, usadas en el `README.md` principal.

- `img/universe.jpg` — nivel Universo (galaxias + estrella de cierre).
- `img/galaxy.jpg` — nivel Galaxia (sistemas como estrellas por salud).
- `img/system.jpg` — nivel Sistema (planetas = tareas, los cinco mundos + hito).
- `img/critical.jpg` — Ruta crítica (constelación numerada hacia el cierre).

Todas son del universo de ejemplo integrado (`plan-galaxy --demo`), no de
datos reales. Se regeneran de forma headless con la receta de captura de
`AGENTS.md` (Playwright + Chrome del sistema, llamando a `goUniverse()`,
`goGalaxy(g)`, `goSystem(s)` y `goCrit()`), verificando cero `pageerror`.
