# ADR-0002: La arquitectura de citas-api se comprueba como una prueba (import-linter)

- **Estado:** aceptada
- **Fecha:** 2026-12-03
- **Decisores:** responsable de calidad de citas-api (autor), revisor asignado (code owner)

## Contexto
La ADR-0001 decide separar citas-api en cuatro capas (`dominio`, `aplicacion`, `adaptadores`,
`api`) con las dependencias apuntando hacia el dominio. Esa decisión solo vale mientras se
cumpla, y se rompe con un único `import`:

- El sistema heredado mezclaba FastAPI, SQLAlchemy, `smtplib` y `datetime.now()` en una sola
  clase (`ServicioCitas`, V(G) de `reservar` = 13), y por eso nadie podía probar las reglas sin
  Docker. Volver a ese estado no exige una decisión, basta un descuido en un PR.
- Una dependencia prohibida puede ser **transitiva**: en la prueba de fuego del Paso H.2, dos
  imports en `dominio/modelos.py` rompieron también el contrato de `aplicacion`, que no se había
  tocado, porque `aplicacion` importa `dominio.modelos` (evidencia E11a). En una revisión
  manual del diff ese efecto no se ve.
- La revisión humana depende de la atención del revisor y del bus factor, que en el código
  heredado era de 1 (80 % de los cambios de `servicio_citas.py` de la misma persona).

## Opciones consideradas
1. **Revisión manual** en cada PR con una lista de comprobación de arquitectura.
2. **Prueba propia con el módulo `ast`** que recorra los imports de `src/` y falle si el dominio
   importa un paquete prohibido.
3. **import-linter** con tres contratos declarativos en `pyproject.toml` (capas y dos
   `forbidden`), ejecutado en G0 (pre-commit) y en G1 (pipeline).
4. No hacer nada y confiar en la ADR-0001 escrita.

## Decisión
Elegimos la opción 3. import-linter construye el grafo completo de imports, también los
indirectos, y con `include_external_packages = true` detecta fastapi, sqlalchemy o smtplib
aunque lleguen a través de otro módulo. Los contratos son configuración y no código nuestro que
haya que mantener (frente a la opción 2), y fallan en segundos y sin depender de nadie (frente
a la 1). La opción 4 no detecta nada.

## Consecuencias
- Positivas: una dependencia que rompa la ADR-0001 no llega ni al commit (G0) y, si alguien se
  salta el hook, el pipeline la bloquea (G1). El mensaje de error enseña la cadena de imports
  completa. Los contratos documentan la arquitectura en un formato ejecutable.
- Negativas (lo que aceptamos pagar): una herramienta más fijada en `requirements-dev.txt`
  (import-linter 2.17). Los contratos solo ven imports: no detectan acoplamientos por otros
  medios (por ejemplo, pasar una sesión de SQLAlchemy como `object`). Existe el riesgo de que
  alguien añada excepciones con `ignore_imports` sin justificarlas.
- Mitigación de ese riesgo: `pyproject.toml` tiene code owners (`.github/CODEOWNERS`), y toda
  excepción `ignore_imports` exige una ADR que la justifique.
- Cómo sabremos si nos equivocamos: si en los Labs 3 a 5 hay más de una excepción
  `ignore_imports` por trimestre, o si una prueba unitaria de `tests/unit/` vuelve a necesitar
  Docker, los contratos no describen bien la arquitectura y hay que revisar esta ADR.
