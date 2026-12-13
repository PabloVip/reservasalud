# Plan de ACS · ReservaSalud · citas-api · v0.1

<!--
Estructura de las diapositivas 3.8.3 (contenido mínimo de cada sección) y 3.8.4
(extracto del plan v3.2 de ReservaSalud) del Tema 3.
Este documento explica el QUÉ y el PORQUÉ. El CÓMO ejecutable vive en el repositorio:
.github/workflows/, .pre-commit-config.yaml, pyproject.toml, sonar-project.properties...
Cada cambio de este plan se hace por Pull Request, como el código.
-->

| Versión | Fecha | Autor | Cambios |
|---|---|---|---|
| 0.0 | — | — | Plantilla vacía |
| 0.1 | 2026-12-03 | Responsable de calidad de citas-api (@PabloVip) | Alcance y línea base medida (Parte C), requisitos RC-1 a RC-5, marco normativo, RACI, Definition of Done, inicio de la estrategia de pruebas, gates G0–G6, plazos de seguridad, métricas, riesgos y revisión del plan |
| 0.1 (cierre del Lab 2) | 2026-12-13 | Responsable de calidad de citas-api (@PabloVip) | G0–G3 implantados con su evidencia (§7), columna v1.0.0 de las métricas (§12), revisor asignado @pablohoyoss (§3) |

## 1. Propósito, alcance y contexto  ·  Lab 2

**Producto.** `citas-api` es la API de reserva de citas de ReservaSalud, una plataforma SaaS de
citas médicas para clínicas privadas en España. Reserva, cancela y consulta citas de tres
especialidades (cardiología, 45 min; dermatología y medicina general, 30 min) y avisa al paciente
por SMS mediante una pasarela que convierte correos en SMS. La usan la web de las clínicas y,
indirectamente, los pacientes. Trata **datos de salud** (qué especialista visita cada paciente y
cuándo), una categoría especial del art. 9 del RGPD.

**Alcance de este plan.** Solo `citas-api` (este repositorio). El portal web, los pagos y el
asistente de IA entran en el Lab 3. Este plan **no** cubre las herramientas de IA que el equipo usa
para desarrollar (asistentes de código), que se rigen por la política de la asignatura; sí cubre la
función de producto que sugerirá huecos de cita (§2).

**Punto de partida (v0.9, medido en la Parte C).** El servicio lo escribió el equipo fundador en un
fin de semana. Todo vivía en `servicio_citas.py`, sin pruebas automáticas.

| Medida | Valor v0.9 | Herramienta y evidencia |
|---|---|---|
| Líneas de código | 431 (de ellas 216 en `src/` y 181 en `servicio_citas.py`; el análisis automático incluye también pruebas y scripts) | SonarQube Cloud, `ncloc` (E4) |
| Deuda técnica · ratio · calificación | 89 min · 0,7 % · A (`servicio_citas.py`: 8 min, 0,1 %) | SonarQube Cloud, modelo SQALE (E4) y cálculo propio (bitácora, C.4) |
| Vulnerabilidades y security hotspots | 7 (3 *blocker*, entre ellas la inyección SQL `S3649`) → seguridad **E** · 0 hotspots | SonarQube Cloud (E4) |
| Duplicación | 0,0 % | SonarQube Cloud (E4) |
| Problemas de Ruff (reglas del proyecto) | 1 (B904) | `ruff check src` (E5) |
| V(G) máxima | 13 (`reservar`); `cancelar` 5, `crear_tablas` 3, `historial` 2 | Ruff C901 (E5) |
| Hotspot | `servicio_citas.py`: 10 cambios × 24 de V(G) = **240**, 16 veces más que `main.py` (3 × 5 = 15) | `git log` + Ruff (E5) |
| Bus factor de `servicio_citas.py` | 1: el 80 % de sus cambios (8 de 10) son de la misma persona | `git shortlog` (E5) |
| Commits con Conventional Commits | 4 de 15 | `git log` (E5) |
| Pruebas automáticas | 1 (la de ejemplo de la plantilla) | `pytest` |
| Vulnerabilidades conocidas | Inyección SQL en `/pacientes/{telefono}/citas`, **crítica** (CVSS 9.8, advisory `GHSA-2976-m4p6-vmmw`); `python-multipart 0.0.17`, sin uso, con CVE altas | Prueba manual (C.5), Trivy (G1, E13a) |

**Características críticas (ISO/IEC 25010:2023) y requisitos de calidad medibles.** El plan
v3.2 de ReservaSalud (Tema 3, §3.8.4) marca como críticas la seguridad, la fiabilidad y la
interacción. Para `citas-api` añadimos la **mantenibilidad**, porque es lo que el diagnóstico
muestra que falla. Cada requisito sigue GQM (Tema 3, §3.3.3): objetivo → pregunta → métrica.

| ID | Característica · subcaracterística | Requisito medible | Cómo se mide (evidencia) | Por qué este umbral |
|---|---|---|---|---|
| RC-1 | Seguridad · Confidencialidad (Tema 1, §1.6) | 0 vulnerabilidades altas o críticas abiertas más allá del plazo de §8 | Semgrep y Trivy en G1, SonarQube Cloud en G2, alertas de Dependabot | Tratamos datos de salud: la línea base tenía una crítica (SQLi) y una dependencia con CVE altas. No hay margen para tolerar ninguna fuera de plazo. |
| RC-2 | Mantenibilidad · Modularidad (Tema 1, §1.6) | 0 contratos de arquitectura rotos en `main` | import-linter en G0 y G1 (E11b) | Un solo import revierte la ADR-0001; el umbral solo puede ser 0. |
| RC-3 | Mantenibilidad · Capacidad para ser probado | Toda regla de negocio de `dominio` y `aplicacion` tiene prueba unitaria que se ejecuta **sin Docker**, y la suite unitaria tarda ≤ 10 ms por prueba de media | `pytest -m "not caracterizacion"` con los contenedores parados (E10b) y `scripts/medir_suites.sh` (E10a) | Línea base: 0 reglas probables sin Docker (la regla de las 24 h no se podía probar). Medido tras la Parte G (E10a, media de 5 ejecuciones): 4,9 ms por prueba unitaria frente a 90,1 ms de caracterización; 10 ms deja margen sin permitir que entre la base de datos. |
| RC-4 | Mantenibilidad · Modificabilidad | V(G) ≤ 10 en cada función de `src/`, y código nuevo con calificación de mantenibilidad A (ratio de deuda ≤ 5 %) | Ruff C901 (`max-complexity = 10`) en G0 y G1; quality gate «Sonar way» en G2 | Línea base: `reservar` con V(G) = 13 necesitaba 13 casos para sus caminos básicos. 10 es el umbral clásico de McCabe y tras la refactorización el máximo es 8. |
| RC-5 | Fiabilidad · Disponibilidad | **Borrador (se mide en el Lab 5):** SLO de «Reservar cita»: ≥ 99,5 % de `POST /citas` sin error 5xx en 30 días y p95 de latencia ≤ 500 ms | Métricas de producción y presupuesto de error (§4, Lab 5) | Aún no hay producción observada. El umbral es un punto de partida del Tema 3 que se ajustará con datos reales. |

## 2. Marco normativo  ·  Lab 2

- **RGPD (Reglamento (UE) 2016/679).** Las citas revelan qué especialista visita cada paciente:
  son datos relativos a la salud (art. 9), que exigen medidas reforzadas (art. 32) y una
  evaluación de impacto (art. 35). Consecuencias para este plan:
  - **Pruebas:** solo datos ficticios (`Paciente Prueba Uno`, teléfonos `600 111 …`). Nunca una
    copia de producción en un entorno de pruebas.
  - **Registros y evidencias:** sin nombres ni teléfonos reales; las evidencias del repositorio
    público solo llevan el código de clase.
  - **Prompts a asistentes de IA:** solo código y datos ficticios. Pegar un registro real en un chat
    externo sería una comunicación de datos de salud a un tercero.
  - **Minimización:** el SMS incluye la especialidad (posible exposición en la pantalla del móvil).
    Se registra como riesgo R5 (§13) para decidirlo con la clínica.
  - **Brechas:** la inyección SQL de la v0.9 permitía leer citas ajenas. Si hubiera estado
    expuesta en producción, sería una brecha notificable en 72 h (art. 33).
- **CRA (Reglamento (UE) 2024/2847).** Se aplica a productos con elementos digitales que se
  comercializan. Un SaaS puro queda fuera salvo que sea la solución de tratamiento remoto de datos
  de un producto, y `citas-api` no lo es: **no se aplica directamente** (véase la práctica de la
  asignatura sobre el CRA). Adoptamos igualmente sus prácticas de gestión de vulnerabilidades
  (SBOM en el Lab 4, avisos de seguridad, actualizaciones).
- **NIS2 (Directiva (UE) 2022/2555).** El sector salud está en el anexo I, pero ReservaSalud
  probablemente queda por debajo de los umbrales de tamaño. Sus clientes (clínicas) sí pueden ser
  entidades obligadas y exigirán por contrato seguridad de la cadena de suministro (art. 21.2.d).
  Por eso G1 incluye SCA y los avisos de seguridad se gestionan en privado.
- **ENS:** no se aplica mientras los clientes sean clínicas privadas.
- **AI Act (Reglamento (UE) 2024/1689).** La función de producto que **sugiere huecos de cita**
  se clasifica en el plan del Tema 3 como de **riesgo mínimo**: optimiza la agenda y no decide
  sobre el diagnóstico ni la prioridad clínica. En el Lab 3 comprobaremos si sigue siéndolo. Si
  llegara a priorizar pacientes por urgencia, podría ser un producto sanitario (MDR) y pasar a
  alto riesgo (art. 6.1). Si conversa con pacientes, tendrá obligaciones de transparencia (art. 50).

## 3. Organización y roles  ·  Lab 2

R = responsable de hacerlo · A = aprueba y rinde cuentas · C = consultado · I = informado.

| Actividad | Autor (responsable de calidad, @PabloVip) | Revisor asignado (code owner, @pablohoyoss) | Profesor (Tech Lead) |
|---|---|---|---|
| Escribir código, pruebas y ADR | R | C | I |
| Revisar y aprobar un PR (G3) | R (lo abre y resuelve los comentarios) | A | I |
| Mantener este plan y sus umbrales | R | C | A |
| Gestionar vulnerabilidades y avisos privados | R | I | A (cumplimiento de plazos) |
| Excepción a un gate (break-glass) | R (la pide en un Issue) | C | A |
| Aprobar una ADR que cambia contratos de arquitectura | R | A | C |

`.github/CODEOWNERS` aplica esta tabla: todo el repositorio, y en especial `docs/quality/`,
`.github/` y `pyproject.toml`, necesita la aprobación de un propietario que no sea el autor.

## 4. Objetivos de calidad (SLI, SLO y presupuesto de error)  ·  Lab 5
<!-- Se completa en el Lab 5. Borrador del SLO de «Reservar cita» en RC-5 (§1). -->

## 5. Estándares y Definition of Done  ·  Lab 2

Un PR está **terminado** cuando cumple todo esto:

1. El título sigue Conventional Commits (`tipo(ámbito): descripción`) y el tipo coincide con la
   casilla marcada en la plantilla.
2. Enlaza el Issue que lo justifica (`Closes #N` o `Refs #N`) y tiene la plantilla rellena.
3. Trata un solo motivo (refactorizar **o** corregir **o** añadir) y, en lo posible, menos de 400
   líneas cambiadas.
4. Pasa G0 en local y G1 y G2 en el pipeline, sin `--no-verify` ni excepciones sin Issue.
5. Las pruebas de caracterización siguen en verde o, si el comportamiento cambia a propósito, el
   cambio se explica y la prueba se actualiza en el mismo PR.
6. Si cambia la arquitectura o una decisión importante, enlaza una ADR.
7. Lo aprueba un code owner que no es el autor (G3), tras resolver los comentarios bloqueantes.
8. Los cambios se han verificado con pruebas o ejecuciones reales **con independencia de la
   herramienta que los produjo** (a mano, con un asistente o con un agente). Quien abre el PR
   responde de cada línea.
9. Si genera una evidencia, está en `docs/evidencias/` y enlazada en `INDICE.md`.

Estilo: Ruff (reglas E, F, W, I, B, UP y C901) con `line-length = 100`; formato `ruff format`.

## 6. Estrategia de pruebas  ·  Lab 2 (inicio) y Lab 3

Inicio (Lab 2): una **pirámide** (Tema 4, §4.2.5 y §4.2.6).

- **Base: pruebas unitarias** de `dominio` y `aplicacion` con dobles (fake de repositorio, spy de
  notificaciones, stub de reloj; escuela clásica, Tema 4, §4.3.4). Se ejecutan sin Docker en
  milisegundos y cubren reglas que dependen de la hora, como la de las 24 h.
- **Medio: pruebas de caracterización/integración** contra PostgreSQL y Mailpit reales. Fijan el
  comportamiento observable (HTTP y SMS) y protegen las refactorizaciones.
- **Cima: extremo a extremo**, a partir del Lab 3.

Objetivo de proporción: al menos un 80 % de pruebas unitarias a medida que crezca la suite
(cálculo de la Parte G con E10a: con 400 pruebas, la pirámide al 90 % tarda ~5,4 s frente a ~36 s si todas
fueran de integración). Cobertura: ≥ 80 % del código nuevo (G2). Técnicas de diseño: partición de
equivalencia y valores límite (horario, regla de las 24 h). Mutación, propiedades y contratos: Lab 3.

## 7. Quality Gates  ·  Lab 2 (G0–G3), Lab 3 (G5), Lab 4 (G4), Lab 5 (G6)

Cada gate con sus cinco elementos (Tema 3, §3.4.2): criterio, umbral, acción, responsable y evidencia.

| Gate | Criterio | Umbral | Acción | Responsable | Evidencia | Estado |
|---|---|---|---|---|---|---|
| **G0** · pre-commit | Estilo y formato (Ruff), secretos (Gitleaks), contratos de arquitectura (import-linter), YAML/TOML válidos, archivos > 500 KB | 0 hallazgos | **Hard**: el commit no se crea | Autor del cambio | `.pre-commit-config.yaml` (hooks fijados por SHA); E12a (Gitleaks), E12b (import-linter) | **Implantado** (Lab 2, PR #27) |
| **G1** · build y seguridad en cada PR | Ruff, import-linter, pytest (caracterización + unitarias), SAST (Semgrep `p/python` + `.semgrep/`), SCA (Trivy) | 0 errores de estilo o contratos; 100 % de pruebas en verde; 0 hallazgos de Semgrep con severidad ERROR; 0 CVE altas o críticas con corrección disponible | **Hard**: check obligatorio en el ruleset de `main` | Autor; el revisor no aprueba en rojo | Checks «G1 · Build, estilo, arquitectura y pruebas», «G1 · SAST (Semgrep)» y «G1 · SCA (Trivy)» de `.github/workflows/calidad.yml`, obligatorios en el ruleset; E13a (Trivy en rojo), E13b, E14a (Semgrep en rojo) | **Implantado** (Lab 2, PR #27) |
| **G2** · calidad del código nuevo | Quality gate «Sonar way» de SonarQube Cloud (Clean as You Code, Tema 3, §3.4.4) | Código nuevo: 0 issues nuevos, 100 % de security hotspots revisados, cobertura ≥ 80 %, duplicación ≤ 3 % | **Hard**: check obligatorio | Autor | Check «G2 · SonarQube Cloud (Sonar way)», obligatorio en el ruleset; E13b, E14d (cobertura del código nuevo en rojo) | **Implantado** (Lab 2, PR #27) |
| **G3** · revisión humana | Aprobación de un code owner distinto del autor, conversaciones resueltas, rama al día | ≥ 1 aprobación de code owner sobre el último push | **Hard**: ruleset «main protegida» | Revisor asignado | `.github/CODEOWNERS` y ruleset «main protegida» (1 aprobación de code owner, aprobaciones caducadas con cada push, aprobación del último push, conversaciones resueltas, 4 checks obligatorios con la rama al día); E2, E14b, E14c | **Implantado** (Lab 2, PR #27) |
| **G4** · artefacto y cadena de suministro | Imagen firmada, SBOM y escaneo de la imagen antes de desplegar | 0 CVE críticas en la imagen; firma verificable | Hard | Autor / plataforma | Pipeline de despliegue (Lab 4) | Planificado |
| **G5** · pruebas de sistema | Pruebas extremo a extremo y de mutación en un entorno de staging | Umbrales a fijar en el Lab 3 | Soft al principio, después hard | Autor | Lab 3 | Planificado |
| **G6** · producción | Despliegue canary vigilado por los SLO | Presupuesto de error no agotado | Hard (rollback automático) | Guardia | Lab 5 | Planificado |

Excepción (break-glass): solo con un Issue que explique el motivo y el riesgo, aprobado por el
Tech Lead, y con un PR de seguimiento que restaure el gate. Nunca `git commit --no-verify` ni un
bypass del ruleset sin ese Issue.

## 8. Seguridad y cadena de suministro  ·  Lab 2 y Lab 4

**Plazos de corrección** desde que se conoce la vulnerabilidad (plan de ReservaSalud, Tema 3,
§3.8.4):

| Severidad | Plazo | Justificación |
|---|---|---|
| Crítica | 48 h | Plan v3.2. La SQLi de la v0.9 (CVSS 9.8) se corrigió con prueba de regresión en el Lab 2. |
| Alta | 7 días | Plan v3.2. |
| Media | 30 días (propuesta v0.1) | No figura en el extracto del plan; se propone y se revisará en v1.0. |
| Baja | Siguiente versión menor (propuesta v0.1) | Ídem. |

**Controles al terminar el Lab 2:**

- **Secretos:** Gitleaks en G0. Cualquier credencial que llegue al historial se rota, no basta con borrarla.
- **SAST:** Semgrep en G1 con `p/python` y la regla propia `sql-construida-con-cadenas` (CWE-89),
  que impide que vuelva la clase de fallo de la v0.9.
- **SCA:** Trivy en G1 (CVE altas y críticas con corrección disponible bloquean) y Dependabot
  (alertas y PR de seguridad agrupados) vigilando también entre PR.
- **Revisión:** SonarQube Cloud (G2) con security hotspots revisados en el código nuevo.
- **Divulgación responsable:** las vulnerabilidades se documentan en **avisos de seguridad
  privados** de GitHub, nunca en Issues públicos, hasta que estén corregidas.
- **Acciones y hooks fijados por SHA** (no por etiqueta), por la lección de `trivy-action` (Lab 1).
- Pendiente para el Lab 4: SBOM, firma de imágenes y G4.

## 9. Despliegue y gestión de cambios  ·  Lab 4

## 10. Observabilidad e incidentes  ·  Lab 5

## 11. Fiabilidad y resiliencia  ·  Lab 5

## 12. Métricas e informes  ·  Lab 2 (línea base) y Lab 5

| Métrica | v0.9 (línea base, Parte C) | v1.0.0 (Parte J) | Fuente |
|---|---|---|---|
| Líneas de código | 431 | 389 (solo `src/`: desde el análisis en CI, `sonar.sources=src` y las pruebas van aparte en `sonar.tests`; la línea base, con análisis automático, contaba también pruebas, scripts y Dockerfile) | SonarQube Cloud `ncloc` |
| Ratio de deuda técnica · calificación | 0,7 % · A | 0,0 % · A (5 min de deuda / (30 × 389) ≈ 0,04 %; 1 code smell) | SonarQube Cloud `sqale_debt_ratio`, `sqale_rating` |
| Vulnerabilidades · security hotspots · calificación de seguridad | 7 · 0 · E | 0 · 0 · A (la última, `secrets:S6698`, se corrigió en el PR #32) | SonarQube Cloud |
| V(G) máxima | 13 (`reservar`) | 8 (`validar_solicitud`); Ruff C901 con `max-complexity = 10` en G0 y G1 | Ruff C901 |
| Hotspot (cambios × V(G)) del archivo principal | 240 (`servicio_citas.py`) | 30 (`api/app.py`: 2 cambios × V(G) 15). Con fusión por squash, «cambios» cuenta PR, no commits | `git log` + Ruff |
| Pruebas automáticas | 1 | 73 (41 de caracterización y 32 unitarias) | pytest |
| Cobertura | 0 % (sin pruebas en CI) | 99,7 % de `src/` (G2, informe de pytest-cov del pipeline) | SonarQube Cloud / pytest-cov |
| Vulnerabilidades altas o críticas abiertas | 2 (SQLi crítica; `python-multipart` con CVE altas) | 0 (SQLi corregida en el PR #17; `python-multipart` eliminada, ADR-0003; 0 alertas abiertas de Dependabot). Siguen abiertos los riesgos R4 y R5 (Issues #25 y #24) | Advisory, Trivy, Dependabot |
| Contratos de arquitectura cumplidos | — (no había) | 3 de 3 (import-linter en G0 y G1) | import-linter |
| Commits de `main` con Conventional Commits | 4 de 15 | 17 de 28 (los 13 del Lab 2, todos) | `git log` |

## 13. Riesgos  ·  Lab 2

| ID | Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|---|
| R1 | **Bus factor = 1**: el 80 % de los cambios de `servicio_citas.py` son de una persona que deja la empresa; nadie más entiende las reglas | Alta (ya está ocurriendo) | Alto | Reglas fijadas en pruebas de caracterización y unitarias legibles (Partes E y G), decisiones en ADR, CODEOWNERS con dos personas y revisión obligatoria (G3), que reparte el conocimiento |
| R2 | Regresión al refactorizar o al corregir comportamientos sospechosos (Issues #6 y #7) | Media | Alto | Caracterización en verde como condición de la DoD; un PR por motivo; corregir solo en PR aparte con su prueba |
| R3 | Nueva vulnerabilidad en una dependencia que hoy está limpia | Alta (se publican CVE cada semana) | Alto (datos de salud) | Dependabot entre PR y Trivy en cada PR; plazos de §8; dependencias mínimas (ADR-0003) |
| R4 | Sin control de acceso: cualquiera que conozca un teléfono o un id lee o cancela citas ajenas (detectado en la auditoría de la IA, F.3) | Media | Alto | Fuera del alcance del Lab 2. Issue #25 y diseño de autenticación con el portal web (Lab 3); hasta entonces, la API no se expone fuera de la red de la clínica |
| R5 | Condición de carrera: reservas simultáneas dan el mismo hueco al mismo profesional. Con 10 peticiones en paralelo al mismo hueco de dermatología (2 profesionales): 3 citas en la v0.9 y **8 tras la refactorización**, que separó la comprobación y el guardado en llamadas distintas (evidencia R5) | Alta en hora punta | Alto (dos pacientes citados a la vez con la misma profesional) | Issue #24: restricción de exclusión en PostgreSQL y prueba concurrente en rojo primero, en un PR aparte (no se mezcla con la refactorización). Indicador: la prueba concurrente debe dar como máximo 2 citas |
| R6 | Degradación de la arquitectura con el tiempo | Media | Medio | Contratos de import-linter en G0 y G1 (RC-2, ADR-0002) |

## 14. Mejora continua y revisión  ·  Lab 2

- **Frecuencia:** al final de cada laboratorio (versiones v0.1 → v1.0 en los Labs 2 a 5) y siempre
  que un incidente, una auditoría o un gate que falla de forma repetida muestren que un umbral no
  sirve.
- **Quién lo aprueba:** cambia por PR como el código. Lo revisa el code owner (G3) y lo aprueba el
  Tech Lead (§3).
- **Historial:** la tabla de versiones de este archivo, el historial de Git de
  `docs/quality/PLAN-ACS.md` y las ADR de `docs/adr/`. Las cifras de cada versión salen de
  evidencias en `docs/evidencias/`.
- **Revisión de umbrales:** los de §1 y §7 se revisan con las mediciones de §12. Un umbral que
  nunca se cumple o que nunca bloquea nada se cambia, justificándolo en el PR.
