He leído la política de uso de IA de la asignatura.

# Declaración de uso de IA · Lab 2 · E049

Herramienta principal: **Claude Code** (Anthropic), un agente que trabaja en mi terminal de Linux
(CachyOS) con acceso al repositorio, a Docker y a la CLI de GitHub (`gh`), con el modelo Claude
Opus 5.5. En la Parte I también usé su extensión para Chrome.

El agente ejecutó la mayor parte del laboratorio: leyó la guía, escribió el código, las pruebas
y los documentos, ejecutó los comandos, generó las evidencias con `scripts/evidencia.sh` y preparó
desde mi cuenta los commits, las Issues y los PR. Los commits y los PR no llevan una línea
`Co-Authored-By` porque así lo decidí. Esta declaración deja constancia de quién hizo qué.

Lo que decidí o hice yo:
- Autoricé publicar el repositorio y operar en GitHub desde mi cuenta.
- Elegí al revisor (primero Irene y después `pablohoyoss`).
- Guardé yo el token de SonarQube como secreto.
- Decidí crear esta declaración.
- Respondo del control de autoría. Mi revisión al repositorio de `pablohoyoss` (F.4) está
  enlazada en la bitácora.

Las revisiones de los PR son de mis revisores. Todo dato de las pruebas, las evidencias y las
consultas es ficticio.

## Entrada 1

- **Herramienta:** Claude Code (agente en la terminal), modelo Claude Opus 5.5
- **Prompt (literal, copiado tal cual):** «haz el siguiente lab Lab2_ReservaSalud_IA» (con el PDF
  de la guía en `~/Descargas`) y después «ya esta el zip», «E049 mi codigo» y «me sale esto»
  (pegando el resumen de SonarQube Cloud).
- **Código recibido (el fragmento, o la ruta del archivo donde está):**
  - las órdenes de la Parte 0 y la Parte A (publicar el repositorio, ruleset, plantilla de PR,
    Dependabot, invitar al revisor);
  - el `compose.override.yaml` local (no versionado) que pone los contenedores en la red del host;
  - la bitácora de la sesión 1 (`docs/lab2-bitacora.md`);
  - las evidencias E1 a E5.
- **Dónde lo usé (parte, archivo o pregunta):** Partes 0, A, B y C (PR #2, #4, #10 y #13).
- **Propósito (para qué lo necesitaba):** preparar el entorno, publicar ReservaSalud y medir la
  línea base: SonarQube, V(G), hotspots, bus factor y la inyección SQL.
- **Qué hace (con mis palabras):**
  - UFW bloqueaba el tráfico entre mi equipo y la red de Docker. El override arranca PostgreSQL,
    Mailpit y la API en la red del equipo, escuchando solo en `127.0.0.1`.
  - La línea base sale de SonarQube Cloud (ratio de deuda 89 / (30 × 431) = 0,7 %), de Ruff (V(G)
    de `reservar` = 13) y de `git log` (hotspot 240 y bus factor 8 de 10 commits de una persona).
- **Evidencia de ejecución:** E1, E2, E2b, E3, E4 y E5 en `docs/evidencias/lab2/`.

## Entrada 2

- **Herramienta:** Claude Code (agente en la terminal)
- **Prompt (literal, copiado tal cual):** el mismo de la entrada 1. El agente siguió la guía parte
  por parte.
- **Código recibido (el fragmento, o la ruta del archivo donde está):**
  - `docs/quality/PLAN-ACS.md` (v0.1) y `docs/adr/0001-arquitectura-hexagonal.md`;
  - la respuesta al `question:` del revisor sobre el riesgo R5;
  - la reproducción de la condición de carrera (evidencia R5) y las Issues #24 y #25.
- **Dónde lo usé (parte, archivo o pregunta):** Parte D (PR #15).
- **Propósito (para qué lo necesitaba):** el plan de ACS con requisitos medibles y gates con sus
  cinco elementos, y contestar la revisión con datos.
- **Qué hace (con mis palabras):** 10 reservas simultáneas al mismo hueco de dermatología, que
  tiene 2 profesionales, dejan 8 citas en lugar de 2. La refactorización separó en dos llamadas
  la comprobación y el guardado, así que el riesgo R5 sube y queda en el Issue #24.
- **Evidencia de ejecución:** `R5_20261207T092206Z.txt` y la conversación del PR #15.

## Entrada 3

- **Herramienta:** Claude Code (agente en la terminal)
- **Prompt (literal, copiado tal cual):** el mismo de la entrada 1.
- **Código recibido (el fragmento, o la ruta del archivo donde está):**
  - `tests/caracterizacion/test_reservar.py`, `test_horario.py`, `test_cancelar_historial.py` y
    `test_seguridad.py`;
  - la consulta parametrizada de `historial`;
  - el aviso privado `GHSA-2976-m4p6-vmmw`.
- **Dónde lo usé (parte, archivo o pregunta):** Parte E (PR #9 y #17).
- **Propósito (para qué lo necesitaba):** fijar el comportamiento actual antes de refactorizar y
  corregir la inyección SQL con una prueba que primero falla.
- **Qué hace (con mis palabras):**
  - Las pruebas llaman a la API dentro del proceso y comprueban la respuesta y el SMS en Mailpit.
  - El horario se prueba con partición de equivalencia y valores límite (07:45, 08:00, 08:15,
    19:15, 19:30 y 19:45).
  - Con la consulta parametrizada, el teléfono viaja como dato (`:t`) y nunca como parte del SQL.
- **Evidencia de ejecución:** E6 (41 pruebas en verde), E7a (rojo) y E7b (verde).

## Entrada 4

- **Herramienta:** Claude Code (agente en la terminal) para la revisión del Paso F.1 y la
  auditoría de F.3. Para la revisión de F.2, un subagente de Claude Code («general-purpose», modelo
  Claude Opus 5.5) en una conversación aparte.
- **Prompt (literal, copiado tal cual):** para F.2, la instrucción de la guía («Actúa como revisor
  senior de código Python. Revisa este archivo como si fuera un Pull Request…») con el contenido de
  `servicio_citas.py`. Está completa en la E8.
- **Código recibido (el fragmento, o la ruta del archivo donde está):**
  `docs/revision-estructural.md` y `docs/evidencias/lab2/E8_revision-ia.md`.
- **Dónde lo usé (parte, archivo o pregunta):** Parte F (PR #12).
- **Propósito (para qué lo necesitaba):** comparar una revisión con SOLID y code smells con la de
  una IA, y clasificar cada comentario de la IA con una prueba.
- **Qué hace (con mis palabras):** de los 18 comentarios de la IA, 13 son correctos, 3 discutibles
  y 2 alucinaciones. La explotación con `/**/` da 404, y un teléfono numérico da 422, no 500. Cada
  clasificación se apoya en una prueba o en una petición a la API local.
- **Evidencia de ejecución:** E8 y las tablas de `docs/revision-estructural.md`.

## Entrada 5

- **Herramienta:** Claude Code (agente en la terminal)
- **Prompt (literal, copiado tal cual):** el mismo de la entrada 1.
- **Código recibido (el fragmento, o la ruta del archivo donde está):**
  - `src/citas_api/dominio/`, `aplicacion/`, `adaptadores/` y `api/`;
  - `tests/unit/` (dobles y pruebas unitarias);
  - `scripts/medir_suites.sh`;
  - los contratos de `[tool.importlinter]` en `pyproject.toml` y la ADR-0002.
- **Dónde lo usé (parte, archivo o pregunta):** Partes G y H (PR #19, #21 y #23).
- **Propósito (para qué lo necesitaba):** separar el dominio de la infraestructura con puertos y
  adaptadores, probar las reglas sin Docker y convertir la arquitectura en una prueba.
- **Qué hace (con mis palabras):**
  - Los casos de uso reciben por el constructor un repositorio, un notificador y un reloj. En las
    pruebas son un fake, un spy y un stub, y así la regla de las 24 h se prueba a cualquier hora.
  - Import-linter falla si el dominio o los casos de uso importan un framework, también a través
    de otro módulo.
- **Evidencia de ejecución:** E9, E10a (90,1 ms frente a 4,9 ms por prueba), E10b, E11a y E11b.

## Entrada 6

- **Herramienta:** Claude Code (agente en la terminal) y su extensión para Chrome
- **Prompt (literal, copiado tal cual):** «te doy acceso a mi buscador para que lo hagas tu porque
  no veo lo de sonarcloud», «cambia el pr a pablohoyoss» y «dame le mensaje para pablohoyoss de lo
  que tiene que hacer».
- **Código recibido (el fragmento, o la ruta del archivo donde está):**
  - `.pre-commit-config.yaml`, `.github/workflows/calidad.yml`, `.semgrep/reservasalud.yml`,
    `sonar-project.properties` y `.github/CODEOWNERS`;
  - la ADR-0003;
  - la configuración del ruleset de `main`;
  - la corrección de `DATABASE_URL` (PR #32).
- **Dónde lo usé (parte, archivo o pregunta):** Parte I (PR #27, PR de prueba #28 a #30, y #32).
- **Propósito (para qué lo necesitaba):** poner en marcha G0 a G3 y ver fallar cada uno.
- **Qué hace (con mis palabras):**
  - Con el navegador, el agente generó el token `reservasalud-ci` y activó «Grouped security
    updates». El token lo guardé yo con `gh secret set`, después de comprobar que era válido.
  - Trivy bloqueó `python-multipart` (4 CVE altas). No se usaba, así que se eliminó (ADR-0003).
  - Cada gate se vio en rojo: Gitleaks, import-linter, Semgrep, la cobertura de SonarQube y la
    fusión sin aprobación.
- **Evidencia de ejecución:** E12a, E12b, E13a, E13b, E14a, E14b, E14c y E14d.

## Entrada 7

- **Herramienta:** Claude Code (agente en la terminal)
- **Prompt (literal, copiado tal cual):** «vamos al siguiente paso», «entonces ya esta terminadO?»
  y «arregla todo».
- **Código recibido (el fragmento, o la ruta del archivo donde está):**
  - el cierre de `docs/quality/PLAN-ACS.md` (§7 y §12) y la versión 1.0.0 de `pyproject.toml`;
  - esta declaración;
  - la bitácora de la sesión 4;
  - la Release v1.0.0 con el paquete de evidencias.
- **Dónde lo usé (parte, archivo o pregunta):** Parte J.
- **Propósito (para qué lo necesitaba):** cerrar el plan con lo que mide hoy el repositorio,
  pasar el verificador sin ningún FALTA y publicar la versión entregada.
- **Qué hace (con mis palabras):** la Release etiqueta en `main` el commit entregado. El paquete
  de evidencias se adjunta con su suma SHA-256, para que se pueda comprobar que no ha cambiado.
- **Evidencia de ejecución:** E15 y la salida de `bash scripts/verificar_lab2.sh`.
