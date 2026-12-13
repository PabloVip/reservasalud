# Bitácora del Lab 2 · ReservaSalud

Una entrada por sesión: qué hice, qué medí, qué me bloqueó y cómo lo resolví.
Las cifras que pide la guía se copian aquí; el anexo de evidencias las referencia.

## Sesión 1 (Partes 0 a C)

### Qué hice
- Parte 0: comprobé el equipo. No trabajo en WSL2 sino en Linux nativo (CachyOS) con Docker Engine,
  así que no hay Docker Desktop; el contenedor de Oracle de Bases de Datos sigue visible.
- Parte A: publiqué el repositorio con sus 15 commits y la etiqueta `lab2-inicio`, activé la
  plantilla de PR (#2) y Dependabot (#4) por Issue → rama → PR, creé el ruleset «main protegida»
  (PR obligatorio, sin force push ni borrado, 0 aprobaciones por ahora) e invité al revisor.
- Parte B: arranqué PostgreSQL, Mailpit y la API, reservé citas y vi los SMS en Mailpit (E3).
- Parte C: medí con SonarQube Cloud, Ruff y el historial de Git, y ataqué mi propia API (E4, E5).

### Parte 0 · versiones
```
$ python3 --version          # con .venv activado (el del sistema es 3.14.10)
Python 3.12.14
$ docker --version
Docker version 29.10.0, build fdd4b8e5da
$ docker compose version
Docker Compose version 5.8.0
$ make --version | head -1
GNU Make 4.4.1
$ docker ps -a --filter name=oralab-26ai
NAMES         STATUS
oralab-26ai   Exited (143) 6 days ago
```

**¿Qué versión de Compose tengo y por qué la guía pide la 2.x o posterior?** Tengo la 5.8.0, el
plugin `docker compose` escrito en Go. La 1.x (`docker-compose`, en Python) está retirada desde
2023 y no entiende lo que usa este proyecto: `depends_on` con `condition: service_healthy` (la API
espera a que PostgreSQL responda), `up --wait` (lo usa `make servicios`) ni la clave `name:` del
proyecto.

### Qué me bloqueó y cómo lo resolví
1. **Python 3.14 en el sistema.** El lockfile está generado con 3.12 y el runner de CI usa 3.12.
   Creé el entorno con `python3.12 -m venv .venv` en lugar de `make entorno` (que usaría 3.14).
2. **Los contenedores no tenían red.** `docker compose up --build` fallaba al instalar las
   dependencias (`Temporary failure in name resolution`), y después ni PostgreSQL ni la API
   respondían desde el host aunque los puertos estaban abiertos. Diagnóstico: UFW está activo con
   `DEFAULT_INPUT_POLICY="DROP"` y `DEFAULT_FORWARD_POLICY="DROP"`, y corta el tráfico entre el host
   y la red bridge de Docker; con `--network host` todo funciona. Solución sin tocar el repositorio
   ni el cortafuegos: un `compose.override.yaml` **local y no versionado** (en `.git/info/exclude`)
   que pone los tres servicios en la red del host, escuchando solo en `127.0.0.1` y con los mismos
   puertos (15432, 11025, 18025, 18000). Compose lo combina solo, así que `make servicios` y
   `make arrancar` funcionan igual. En CI no hace falta: el runner usa la red normal.
3. **Puertos distintos de la guía.** El `compose.yaml` del repositorio usa los puertos estándar +
   10000 (la API en `localhost:18000/docs` y Mailpit en `localhost:18025`), así que adapté las
   órdenes de la guía a esos puertos.

### Parte A · ✎ Un cambio y cómo comprobé que era correcto
El PR #4 (Dependabot). Antes de fusionarlo comprobé que el diff era solo un `git mv` de
`plantillas/dependabot.yml` a `.github/dependabot.yml` (GitHub lo muestra como renombrado al
100 %, sin cambios de contenido) y que el YAML era válido. Después de fusionarlo, la prueba de que
funciona llegó sola: en pocos minutos Dependabot abrió el PR #5, que sube `python-multipart` de
0.0.17 a 0.0.31 dentro del grupo `parches-de-seguridad`. Es decir, lee la configuración y aplica el
agrupado de seguridad que pide.

### Parte B · ✎ Reglas de negocio de `reservar` y `cancelar`
En el orden en que se comprueban (el orden es observable: con dos errores gana el primero).

`reservar` (`POST /citas`):
1. Especialidad que no está en `DURACIONES` → 422 «Especialidad desconocida».
2. Paciente o teléfono vacíos → 422 «Faltan datos del paciente».
3. Teléfono sin espacios que, quitando los `+` iniciales, no es numérico o tiene menos de 9
   dígitos → 422 «Teléfono no válido».
4. Fecha que no es ISO 8601 → 422 «Fecha no válida».
5. Inicio anterior a ahora → 422 «No se puede reservar en el pasado».
6. Sábado o domingo → 422 «La consulta no abre en fin de semana».
7. Minuto que no es múltiplo de 15 o segundos ≠ 0 → 422 «Las citas empiezan cada 15 minutos».
8. Hora antes de las 08:00 o después de las 19:30 → 422 «Fuera del horario de consulta».
9. Duración: cardiología 45 min, el resto 30.
10. Se asigna el primer profesional de la especialidad (por id) que no tenga una cita activa **que
    empiece a la misma hora**. Si no queda ninguno → 409 «No hay profesionales libres».
11. Éxito → 201 con `id`, `profesional`, `especialidad`, `inicio`, `fin`, y SMS «Cita confirmada».
- Además, FastAPI responde 422 (con el detalle de Pydantic) si falta un campo o no es una cadena.

`cancelar` (`DELETE /citas/{id}`):
1. La cita no existe → 404 «La cita no existe».
2. Estado distinto de `activa` → 409 «La cita ya estaba cancelada».
3. Ya ha empezado → 409 «La cita ya ha pasado».
4. Faltan menos de 24 h → 409 «Solo se puede cancelar con 24 horas de antelación».
5. Éxito → 204 sin cuerpo y SMS «Cita cancelada».

Las tres solicitudes rechazadas que probé: 07:00 («Fuera del horario de consulta»), `podologia`
(«Especialidad desconocida») y 10:10 («Las citas empiezan cada 15 minutos»); y `DELETE /citas/99`
(404).

### Parte B · ✎ Mapa de componentes
```mermaid
flowchart LR
  C[navegador / curl] -->|HTTP JSON| M[main.py · FastAPI]
  M --> S[ServicioCitas]
  S -.->|create_engine · SQL| P[(PostgreSQL)]
  S -.->|smtplib.SMTP| X[Mailpit / pasarela SMS]
  S -.->|datetime.now| R[reloj del sistema]
  linkStyle 2,3,4 stroke:red,stroke-width:2px
```
**¿Cuántas flechas rojas y qué significa?** Tres: base de datos, SMTP y reloj, y las tres las crea
o las llama `ServicioCitas` por su cuenta. Para probar `reservar` sin Docker habría que sustituir las
tres, y no se puede porque no se le pasan desde fuera: o se arranca todo el mundo real, o no se
prueba. Y aunque se arranque, el reloj no se controla, así que las reglas que dependen de «ahora»
(pasado, 24 h) dan resultados distintos según el momento.

### Parte C · ✎ Línea base de SonarQube Cloud (rama `main`, análisis automático)
| Medida | Valor | Qué me dice |
|---|---|---|
| Lines of Code | **431** (603 líneas físicas) | El análisis automático cuenta todo: `src/` (216, de ellas 181 en `servicio_citas.py`), `tests/` (80), `scripts/` (125) y el `Dockerfile` (10). El código de la API es la mitad. |
| Maintainability rating y número de issues | **A** · 10 issues (1 alta: `python:S3776`, complejidad cognitiva 18 en `reservar`; 9 medias en `verificar_lab2.sh`) | Según SonarQube el código es mantenible. Choca con lo que medí con Ruff y con Git (abajo). |
| Technical Debt | **89 min** (1 h 29 min) | Muy poca deuda en absoluto, y el 82 % (73 min) está en un script del profesor, no en la API. |
| Technical Debt Ratio | **0,7 %** | Muy por debajo del 5 % de la A. Lo compruebo a mano en C.4. |
| Security issues y Security Hotspots | **7 vulnerabilidades** (3 *blocker*: la **inyección SQL** `pythonsecurity:S3649` en `historial` y la contraseña de PostgreSQL en `compose.yaml` y `servicio_citas.py`; 2 medias en el `Dockerfile`; 2 bajas por SMTP sin STARTTLS) → **calificación de seguridad E** · 0 security hotspots | Aquí sí suena la alarma: la peor calificación posible por una vulnerabilidad *blocker*. |
| Duplications | **0,0 %** | No hay bloques copiados literalmente. El SMS repetido en `reservar` y `cancelar` es una duplicación de estructura que el detector de bloques no ve. |

Además: 18 issues de fiabilidad «alta» (`shell:S7688`, usar `[[` en vez de `[`), todos en los scripts `.sh`; la calificación de fiabilidad es A porque son code smells, no bugs.

### Parte C · ✎ V(G) de `cancelar`, `reservar` y umbral propuesto
1. **Pregunta.** ¿Cuántos caminos independientes tiene `cancelar` y cuántas pruebas necesita?
2. **Datos.** El código de `cancelar` (l. 143–174 de la versión heredada). Unidad: predicados.
3. **Fórmula.** V(G) = P + 1.
4. **Sustitución.** Predicados: `if fila is None`, `if fila.estado != "activa"`,
   `if fila.inicio < datetime.now()` y `if fila.inicio - datetime.now() < timedelta(hours=24)`.
   El `with` y los `raise` no son decisiones. P = 4 → **V(G) = 4 + 1 = 5**.
5. **Comprobación.** Ruff informa `cancelar is too complex (5 > 1)`: coincide.
6. **Interpretación.** Hacen falta al menos 5 pruebas. Hoy, sin controlar el reloj, puedo escribir
   **3**: cita inexistente (404), ya cancelada (409) y cancelación con más de 24 h (204). «Ya ha
   pasado» es imposible por la API (no deja reservar en el pasado) y «menos de 24 h» depende de la
   hora a la que se ejecute la prueba.

Ruff para `reservar`: **V(G) = 13**. **Umbral propuesto para el código nuevo: V(G) ≤ 10.** Es el
umbral clásico de McCabe. Con 13, `reservar` necesitaba 13 casos solo para recorrer sus caminos
básicos y mezclaba tres responsabilidades. 10 obliga a partir funciones así sin castigar una
validación normal. Lo he llevado al plan (RC-4) y al pipeline (Ruff C901, `max-complexity = 10`).

### Parte C · ✎ Hotspots y bus factor
| Archivo | Cambios (commits) | Suma de V(G) de sus funciones | Cambios × V(G) |
|---|---|---|---|
| `src/citas_api/servicio_citas.py` | 10 | 1 + 3 + 13 + 5 + 2 = 24 (`__init__`, `crear_tablas`, `reservar`, `cancelar`, `historial`) | **240** |
| `src/citas_api/main.py` | 3 | 5 (cinco rutas con V(G) = 1) | 15 |

- **Hotspot:** `servicio_citas.py`, con una puntuación 16 veces mayor que la de `main.py`.
- **Bus factor:** 8 de sus 10 cambios (80 %) son de Marta Ruiz, y también los 3 de `main.py`. Si
  se va, nadie conoce por qué las reglas son como son: bus factor 1 (Tema 2, §2.2). Es el riesgo R1
  del plan.
- **Conventional Commits:** 4 de 15 (`fix: cardiología dura 45 minutos`, `docs: README`,
  `feat(dominio): …` y `chore: punto de partida del Lab 2`). Del equipo fundador, solo 2 de 13.
  Mensajes como «wip justificantes» o «hotfix horario hasta 19:30» no dicen qué tipo de cambio son.

### Parte C · ✎ Ratio de deuda técnica
1. **Pregunta.** ¿Qué proporción del coste de escribir citas-api habría que invertir para eliminar su
   deuda técnica, y qué calificación le corresponde?
2. **Datos.** L = 431 líneas (`ncloc`, E4). D = 89 min (`sqale_index`, E4: 1 h 29 min, menos de un
   día, así que no hay que convertir días de 8 h). c = 30 min/línea.
3. **Fórmula.** Ratio = D / (c × L).
4. **Sustitución.** Ratio = 89 min / (30 min/línea × 431 líneas) = 89 / 12 930 = 0,00688 = **0,69 %**.
5. **Comprobación de sentido.** Con D = 0 saldría 0 %. SonarQube muestra `sqale_debt_ratio` = 0,7:
   coincide al redondear.
6. **Interpretación.** Calificación de mantenibilidad **A** (hasta el 5 %). **No refleja el miedo
   del equipo a tocar el código.** Si miro solo `servicio_citas.py`, SonarQube le asigna 8 min de
   deuda para 181 líneas (0,1 %), la mejor nota de todo el repositorio. Y sin embargo es el hotspot
   (240, 16 veces `main.py`), tiene la función con V(G) = 13, un bus factor de 1, no se puede
   probar sin Docker y esconde una vulnerabilidad crítica. El modelo SQALE suma infracciones de
   reglas locales. No ve que una clase hable con tres sistemas externos, ni el historial de cambios,
   ni si el código se puede probar. Por eso el plan combina métricas (GQM, RC-1 a RC-4) en lugar de
   fiarse del ratio.

### Parte C · ✎ Severidad de la inyección SQL
Le asigné **crítica**, CVSS 3.1 `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H` = **9.8**. Sin autenticación
y desde la red se leen las citas de todos los pacientes (`x'OR'1'='1`). Además, quitar los espacios
no protege: con un tabulador (`%09`) como separador se apilan sentencias, y
`x';SELECT%09pg_sleep(3);--` hace que la respuesta tarde 3,02 s (lo probé solo contra mi API local,
con una sentencia que no modifica nada). Eso significa que también se podrían modificar o borrar
datos. Son datos de salud (RGPD art. 9). Según el plan de ReservaSalud (crítica 48 h · alta 7
días), **dispongo de 48 horas**. Borrador de aviso privado: `GHSA-2976-m4p6-vmmw`.
¿La detectó SonarQube en C.1? **Sí**: `pythonsecurity:S3649` «SQL Injection via HTTP request in
ServicioCitas.historial()», de tipo vulnerabilidad y severidad **blocker**, en la línea 179. Su
análisis de flujo de datos sigue el teléfono desde la ruta HTTP hasta `text()`. Es la causa
principal de la calificación de seguridad E. Ruff no la vio (solo informó el B904). SonarQube
tampoco dice nada del apilamiento de sentencias: la severidad crítica sale de mi propia prueba.

## Sesión 2 (Partes D a F)

### Qué hice
- Parte D: escribí el plan de ACS v0.1 (`docs/quality/PLAN-ACS.md`) y la ADR-0001 en el PR #15
  (Issue #14). El plan parte de la línea base de la Parte C y tiene los requisitos RC-1 a RC-5,
  el marco normativo, la tabla RACI, la Definition of Done, los gates G0 a G6 con sus cinco
  elementos, los plazos de seguridad (crítica 48 h, alta 7 días) y los riesgos R1 a R6.
- Parte E: 41 pruebas de caracterización en verde (E6; la suite en el PR #9 y la de seguridad en
  el #17), con los SMS comprobados en Mailpit.
  Dos comportamientos sospechosos se fijan tal cual y se abren como Issues en lugar de corregirlos:
  #6 (dos citas de cardiología solapadas para la misma profesional) y #7 (una cita de cardiología
  a las 19:30 termina a las 20:15, después del cierre).
- Paso E.5: la prueba de inyección SQL en rojo (E7a, `1 failed`) y en verde con la consulta
  parametrizada (E7b, `1 passed`), en el mismo PR #17. Creé el aviso de seguridad privado
  `GHSA-2976-m4p6-vmmw` (crítico) y lo cerré indicando la versión corregida.
- Parte F: revisión estructural propia (9 hallazgos) y revisión con IA (E8) auditada comentario a
  comentario en `docs/revision-estructural.md` (PR #12).

### Parte E · ✎ Partición de equivalencia de la hora de inicio
Las validaciones de `reservar` van en este orden: especialidad, datos, fecha legible, pasado, fin de
semana, minuto múltiplo de 15 (y segundos a 0) y, por último, el horario. El orden importa: con dos
errores gana el primero (`test_con_dos_errores_gana_la_primera_validacion`).

| Clase de equivalencia de la hora de inicio | ¿Válida o no válida? | Representante elegido |
|---|---|---|
| Antes de la apertura | No válida («Fuera del horario de consulta») | 06:00 |
| Dentro del horario, en múltiplos de 15 minutos | Válida (201) | 10:30 |
| Después del último inicio permitido | No válida («Fuera del horario de consulta») | 21:00 |
| Minuto que no es múltiplo de 15 | No válida («Las citas empiezan cada 15 minutos») | 10:10 (y 10:00:30 para los segundos) |
| Sábado o domingo | No válida («La consulta no abre en fin de semana») | El sábado y el domingo de dentro de dos semanas, a las 10:00 |

### Parte E · ✎ Valores límite
El código usa `inicio.time() < 08:00` y `inicio.time() > 19:30`: con `<` y `>` estrictos, los
**dos límites son válidos**. Como las citas van cada 15 minutos, «justo debajo» y «justo encima»
son 15 minutos menos y más (un 07:59 no prueba el límite: lo rechaza antes la regla de los 15
minutos).

| Límite | Valor justo debajo | Valor en el límite | Valor justo encima |
|---|---|---|---|
| Apertura (08:00), con paso de 15 min | 07:45 → no válida | 08:00 → válida | 08:15 → válida |
| Último inicio (19:30), con paso de 15 min | 19:15 → válida | 19:30 → válida | 19:45 → no válida |

Las dos tablas son una sola prueba parametrizada con `ids` legibles («EP-dentro-10:30»,
«BVA-07:45»…), más el fin de semana parametrizado y los segundos distintos de cero. La pregunta
incómoda: una cita de cardiología a las 19:30 dura 45 minutos y **termina a las 20:15**. La API la
acepta, porque la regla solo mira la hora de inicio. Se fija tal cual y queda en el Issue #7.

### Parte E · La regla de las 24 horas
No la caractericé. Para cancelar con menos de 24 h, la cita tiene que empezar mañana, y mañana
puede ser sábado (no se puede reservar) o pueden ser ya más de las 19:30. La prueba pasaría o
fallaría según el día y la hora de ejecución: sería **no determinista**. El problema es que
`ServicioCitas` llama a `datetime.now()` por su cuenta. Se resuelve en la Parte G con el puerto
`Reloj`.

### Parte F · Revisión estructural y auditoría de la IA
Las tablas están en [`docs/revision-estructural.md`](revision-estructural.md):
- F.1: 9 hallazgos con SOLID y code smells, cada uno con su comentario en Conventional Comments.
- F.2: la respuesta íntegra de la IA está en la evidencia
  [E8](evidencias/lab2/E8_revision-ia.md), con la herramienta, la fecha y el medio.
- F.3: de sus 18 comentarios, **13 correctos, 3 discutibles y 2 alucinaciones**. La primera
  alucinación: la explotación con `/**/` + `UNION` devuelve 404 en esta API. La segunda: un
  teléfono numérico no da 500 sino 422.
- ✎ La comparación de las dos revisiones está al final de ese documento. Resumen: la IA vio la
  condición de carrera y la falta de control de acceso, que yo no había visto. No vio el
  apilamiento de sentencias con tabulador, que es lo que hace crítica la inyección.

### Parte F · Mi revisión al repositorio del compañero (F.4)
Reviso el repositorio de `pablohoyoss` (`pablohoyoss/reservasalud`), con Conventional Comments:

| PR | Etiqueta | Comentario | Respuesta |
|---|---|---|---|
| #10 (plan de ACS) | `question:` | [El umbral «V(G) ≤ 5 por función nueva» de G0 no se puede medir con Ruff C901, que comprueba todas las funciones del archivo: `reservar` (V(G) = 13) haría fallar G0 sin haberla tocado](https://github.com/pablohoyoss/reservasalud/pull/10#discussion_r4798248875) | Me dio la razón: excepción temporal con `per-file-ignores` hasta eliminar `servicio_citas.py` en la Parte G, y aclaró G0 y RC-3 en el plan con un commit nuevo en el PR |
| #13 (caracterización) | `question:` | [`dia_laborable()` usa `datetime.now()`, igual que la regla de las 24 h: ¿pasarán estas pruebas a `RelojFijo`?](https://github.com/pablohoyoss/reservasalud/pull/13#issuecomment-7409540711) | No: la caracterización se queda con el reloj real y las unitarias usan `RelojFijo` |
| #24 (gates G0–G2) | `suggestion:` | [Trivy solo analiza `requirements.txt`, pero el CI también instala `requirements-dev.txt`](https://github.com/pablohoyoss/reservasalud/pull/24#pullrequestreview-6202578436) | Lo apuntó en su Issue #26 para un PR aparte |

Además aprobé sus PR [#24](https://github.com/pablohoyoss/reservasalud/pull/24#pullrequestreview-6202578436) y [#29](https://github.com/pablohoyoss/reservasalud/pull/29#pullrequestreview-6202708188) (cierre del plan) explicando qué comprobé.

### Parte D · La revisión del PR del plan
- Irene, entonces mi revisora asignada, aprobó el PR #15 sin etiqueta de Conventional Comments.
- `pablohoyoss`, que después pasó a ser mi revisor (Parte J), dejó un `question (non-blocking):`
  sobre el riesgo R5 (condición de carrera):
  ¿cómo lo reproduje? Respondí en el PR con la reproducción: 10 reservas simultáneas al mismo
  hueco de dermatología, que tiene 2 profesionales. Él aprobó el PR antes de fusionarlo.
- Al repetirla sobre el código refactorizado, el resultado es **peor que en el heredado**: entran
  8 citas en vez de 3 (evidencia R5 en el PR #15). La refactorización separó la comprobación y el
  guardado, y las pruebas de caracterización no lo ven porque son secuenciales.
- Lo dejé en el plan (§13: R5 pasa a probabilidad e impacto altos) y en el Issue #24. El control
  de acceso, el otro hallazgo de la IA, quedó en el Issue #25. No los corrijo en este laboratorio,
  porque la guía no permite mezclar correcciones con la refactorización.

### Qué me bloqueó y cómo lo resolví
1. **Conflicto en `INDICE.md` en el PR #12.** Dos PR añadían filas al índice a la vez. Lo resolví
   con `git merge main` en la rama, sin `rebase` ni `push --force`, porque el PR ya estaba
   publicado.
2. **Comprobar las afirmaciones de la IA.** Cada comentario lo contrasté con una prueba que ya
   existía o con una petición contra mi API local. Así encontré las dos alucinaciones.

## Sesión 3 (Partes G y H)

### Qué hice
- Parte G (PR #19): refactoricé a puertos y adaptadores por pasos pequeños, con la caracterización
  en verde después de cada uno (E9):
  - dominio (`errores`, `modelos`, `puertos`);
  - casos de uso (`ReservarCita`, `CancelarCita`, `ConsultarHistorial`);
  - adaptadores (SQL, SMTP y reloj del sistema);
  - raíz de composición en `api/app.py`;
  - y, al final, eliminé `servicio_citas.py`.

  La V(G) máxima de `src/` baja de 13 (`reservar`) a 8.
- Pruebas unitarias (PR #21): 31 pruebas con un fake (`RepositorioEnMemoria`), un spy
  (`NotificadorEspia`) y un stub (`RelojFijo`). Incluyen la regla de las 24 h con valores límite.
  Pasan con Docker parado (E10b).
- Parte H (PR #23): tres contratos de import-linter y la ADR-0002. La prueba de fuego (E11a) rompe
  dos contratos y el verde final (E11b) da `Contracts: 3 kept, 0 broken`.

### Parte G · ✎ Flechas rojas convertidas en puertos
Las tres flechas rojas del mapa de la Parte B son ahora los tres puertos de `dominio/puertos.py`:
- `create_engine` y el SQL → `RepositorioCitas`;
- `smtplib.SMTP` → `Notificador`;
- `datetime.now()` → `Reloj`.

**¿Por qué el reloj es un puerto y no una simple llamada a `datetime.now()`?** Porque «ahora» es
una entrada más de las reglas de negocio: no se puede reservar en el pasado, y no se puede cancelar
con menos de 24 h. Si el caso de uso llama a `datetime.now()` por su cuenta, esa entrada queda
oculta y cambia en cada ejecución. Con el puerto, la prueba le pasa un `RelojFijo` y sabe
exactamente qué hora es: 23 h 59 min de antelación se rechaza, 24 h 00 min se permite (la condición
es `inicio - ahora < 24 h`) y 24 h 01 min se permite. En producción, `RelojSistema` devuelve la hora
real. Es lo que convierte la regla de las 24 h, imposible de probar en la Parte E, en tres pruebas
deterministas de milisegundos.

### Parte G · ✎ Valores medidos, cálculo y respuesta del paso 6 (G.8)
Mis medidas (E10a: `scripts/medir_suites.sh`, cinco ejecuciones de cada suite, sin caché):

| Suite | Pruebas | Media de 5 ejecuciones | Por prueba |
|---|---|---|---|
| Caracterización (HTTP + PostgreSQL + Mailpit) | 41 | 3,692 s | **tc = 90,1 ms** |
| Unitarias (dobles en memoria) | 31 | 0,153 s | **tu = 4,9 ms** |

1. **Pregunta:** con N = 400 pruebas, ¿cuánto tarda la suite si todas son como las de
   caracterización y cuánto con una pirámide del 90 % de unitarias?
2. **Datos:** tc = 90,1 ms; tu = 4,9 ms; N = 400; f = 0,9.
3. **Fórmulas:**
   - T_todas = N × tc
   - T_pirámide = f × N × tu + (1 − f) × N × tc
4. **Sustitución:**
   - T_todas = 400 × 90,1 ms = 36 040 ms = **36,0 s**
   - T_pirámide = 0,9 × 400 × 4,9 ms + 0,1 × 400 × 90,1 ms = 1 764 ms + 3 604 ms = 5 368 ms =
     **5,4 s**
   - Cociente = 36,04 / 5,37 ≈ **6,7**
5. **Comprobación de sentido:**
   - Con f = 0 las dos fórmulas dan 36,0 s.
   - Con f = 1 la suite tarda 400 × 4,9 ms = 1,96 s.
   - El cociente, 6,7, está entre 1 y tc / tu = 90,1 / 4,9 ≈ 18,4.
6. **Interpretación y decisión:** la pirámide es unas 6,7 veces más rápida. Con 30 ejecuciones al
   día ahorra (36,0 − 5,4) × 30 ≈ 920 s, unos 15 minutos por persona y día.
   - **Requisito de capacidad para ser probado:** la suite unitaria cumple el RC-3 del plan.
     Cada regla de `dominio` y `aplicacion` tiene prueba unitaria que pasa con Docker parado
     (E10b), y la media es de 4,9 ms por prueba, por debajo del umbral de 10 ms.
   - **Regla de las 24 h:** ahora es determinista, porque el `RelojFijo` fija «ahora» y las tres
     pruebas límite dan siempre el mismo resultado, a cualquier hora y cualquier día.

### Parte H · ✎ ¿Por qué se rompe también el contrato de los casos de uso?
En la prueba de fuego solo añadí imports prohibidos en `dominio/modelos.py`, y aun así se rompen
**dos** contratos (E11a). El segundo, «Los casos de uso solo hablan con puertos», se rompe porque
`aplicacion/citas.py` importa `dominio.modelos`, y `modelos` importa `sqlalchemy`. Import-linter
recorre el grafo de imports completo, así que la cadena `aplicacion.citas → dominio.modelos →
sqlalchemy` cuenta como si `aplicacion` importara `sqlalchemy`. Y en la práctica es así: al
importar el caso de uso se carga SQLAlchemy, y una prueba unitaria del caso de uso ya no podría
ejecutarse sin él.

Lo que me dice sobre las dependencias transitivas:
- Una dependencia es todo lo que se alcanza, no solo lo que se escribe en el archivo. Por eso el
  dominio tiene que ser la capa más limpia: lo que entra en él contamina a todas las capas que
  dependen de él.
- Una revisión que solo mire el archivo cambiado no lo vería, porque `aplicacion/` no aparece en
  el diff. El contrato sí lo ve, en segundos.

### Qué me bloqueó y cómo lo resolví
1. **Ramas encadenadas y fusión con squash.** Había creado cada rama a partir de la anterior. Al
   fusionar con squash, los commits de `main` ya no coincidían con los de mis ramas. Recreé cada
   rama desde `main` actualizada con `cherry-pick` antes de generar sus evidencias, y así cada
   evidencia sale del commit que de verdad se fusiona.
2. **El hook de pre-commit en ramas sin configuración.** El hook estaba instalado en `.git/hooks`
   antes de que `.pre-commit-config.yaml` llegara a esas ramas, y pre-commit se niega a ejecutarse
   sin configuración. Usé `PRE_COMMIT_ALLOW_NO_CONFIG=1` solo en esas ramas, nunca `--no-verify`.
   Desde la Parte I la configuración está en el repositorio y G0 se ejecuta en cada commit.

## Sesión 4 (Partes I y J)

### Qué hice (Parte I)
Todo en la rama `ci/gates-g0-g2` (PR #27, Issue #26):
- **G0:** `pre-commit install` y `pre-commit run --all-files` en verde.
- **G1 y G2:**
  - `calidad.yml` con las acciones fijadas por SHA;
  - la regla propia de Semgrep `sql-construida-con-cadenas`;
  - `sonar-project.properties`;
  - el análisis automático de SonarQube Cloud desactivado y el token `reservasalud-ci` guardado
    como secreto `SONAR_TOKEN`.
- **I.4:** el primer pipeline sale con 3 jobs en verde y Trivy en rojo (E13a). Trivy encuentra
  `Total: 4 (HIGH: 4)` en `python-multipart 0.0.17`: CVE-2024-53981, CVE-2026-24486,
  CVE-2026-42561 y CVE-2026-53539.
  - Nadie la usa: `grep` sin resultados, entró en `af6ec61 wip justificantes` y `Required-by`
    está vacío.
  - La eliminé y regeneré el lockfile; las 72 pruebas siguen en verde.
  - Escribí la ADR-0003 y cerré el PR #5 de Dependabot con un comentario que la enlaza.
  - Resultado: cuatro checks en verde (E13b). SonarQube muestra el PR con el quality gate en OK.
- **G3:**
  - `.github/CODEOWNERS` con `@PabloVip` y `@pablohoyoss`, que pasa a ser mi revisor en lugar de Irene.
  - Endurecí la regla «main protegida»: 1 aprobación, aprobaciones caducadas con cada push nuevo,
    revisión de code owner, aprobación del último push y conversaciones resueltas.
  - Los cuatro checks son obligatorios, con la rama al día.
  - Añadí también `C90` con `max-complexity = 10` a Ruff (RC-4), que se cumple en G0 y G1.

### Pruebas de fuego (I.6): cada gate visto en rojo
| Gate | Prueba de fuego | Resultado | Evidencia |
|---|---|---|---|
| G0 | Token `ghp_…` falso, generado al momento, en `src/citas_api/token_prueba.py` | Gitleaks: `leaks found: 1` (regla `github-pat`, valor ocultado), el commit no se crea | E12a |
| G0 | `from sqlalchemy import text` en `dominio/modelos.py` | import-linter: 2 contratos rotos (el de casos de uso, por la dependencia transitiva), el commit no se crea | E12b |
| G1 | Consulta del historial con f-string (PR #28) | «G1 · SAST (Semgrep)» falla con `sql-construida-con-cadenas`. G0 no la ve | E14a |
| G2 | Función nueva de ~25 líneas sin pruebas (PR #30, opcional) | «Sonar way» falla: cobertura del código nuevo del 3,7 % < 80 % | E14d |
| G3 | Una línea en la bitácora, fusionar sin aprobación (PR #29) | `the base branch policy prohibits the merge`; `BLOCKED` y `REVIEW_REQUIRED` | E14b, E14c |

Los PR #28, #29 y #30 se cerraron sin fusionar y sus ramas se borraron. Sus evidencias están en la
rama de la Parte I.

- **¿Y G2?** Falla la condición de **cobertura del código nuevo**: 3,7 % frente al mínimo del
  80 %. Las demás condiciones de «Sonar way» siguen en OK: fiabilidad, seguridad, mantenibilidad,
  duplicación y hotspots.
- **Por qué el umbral se aplica al código nuevo:** si se exigiera el 80 % sobre todo el proyecto,
  la deuda heredada bloquearía cualquier PR. Medido sobre lo que cambia el PR, el gate impide
  empeorar sin obligar a arreglar el pasado de golpe (Clean as You Code).
- **Lo que no esperaba:** en el PR de los gates, SonarQube solo mostró 4 condiciones, sin
  cobertura ni duplicación. Ese PR apenas añade código a `src/`, y SonarQube no aplica esas dos
  condiciones cuando el código nuevo tiene menos de 20 líneas. Por eso la función de prueba tiene
  más de 20.
- **Defensa en profundidad:** en el PR #28 también falló el job de pruebas. Lo detectó la prueba
  de inyección SQL que dejé en la caracterización (`test_historial_no_es_vulnerable_a_inyeccion_sql`).

### Parte I · ✎ Trivy en el pipeline frente a Dependabot
- **Ventaja de Trivy en el pipeline:**
  - Es un **gate**: decide si un PR entra o no, en el momento del cambio. Revisa exactamente el
    lockfile de ese PR y lo bloquea antes de fusionar, así que en `main` no entra una dependencia
    con una CVE alta conocida.
  - Avisa a quien hace el cambio, cuando todavía es barato corregirlo.
  - Se puede afinar: aquí solo bloquea lo alto y lo crítico que tiene corrección.
- **Su límite:** solo mira cuando se ejecuta el pipeline. Si mañana se publica una CVE de una
  dependencia que hoy está limpia, Trivy no dirá nada hasta el siguiente PR o push. Mientras
  tanto `main` estará expuesta sin que nadie lo sepa.
- **Ventaja de Dependabot:**
  - **Vigila de forma continua** contra la base de avisos de GitHub. Avisa en cuanto se publica
    la CVE, aunque nadie toque el código, y abre solo el PR que la corrige.
  - Informa de todas las severidades: aquí tenía 8 alertas (4 altas, 1 media y 3 bajas), todas de
    `python-multipart`, frente a las 4 altas que muestra Trivy con su filtro.
- **Su límite:** no bloquea nada. Su PR es una propuesta. Aquí proponía subir a 0.0.31 y la
  decisión correcta era eliminar la dependencia (ADR-0003): la herramienta propone y el ingeniero
  decide.
- **Conclusión:** se complementan. Trivy **previene** en cada cambio y Dependabot **detecta** con
  el paso del tiempo. Para cubrir el hueco de Trivy, el siguiente paso sería ejecutar también el
  pipeline de forma programada (`schedule`) sobre `main`.

### Qué me bloqueó y cómo lo resolví
1. **Ruff 0.17 reescribía una evidencia.** `pre-commit run --all-files` falló en `ruff-format`
   porque Ruff ahora formatea el código Python dentro de los bloques de Markdown. Estaba cambiando
   la respuesta íntegra de la IA en la E8, y las evidencias no se retocan. Deshice el cambio y
   añadí `extend-exclude = ["docs/evidencias"]` en `pyproject.toml`, que vale para G0 y para G1.
2. **SonarQube respondía «Not authorized or organization not found».** La organización
   (`pablovip`) y la clave del proyecto eran correctas, y en SonarQube el token figuraba como
   «Last used: Never»: el secreto no contenía el token, porque la copia al portapapeles había
   fallado.
   - Revoqué ese token y generé otro.
   - Antes de guardarlo lo comprobé contra `api/authentication/validate`, sin mostrarlo en
     pantalla.
   - Lo guardé con `gh secret set` y relancé solo los jobs fallidos.
3. **Los PR de prueba necesitaban el workflow.** `main` todavía no tiene `calidad.yml`, así que
   las ramas de las pruebas de fuego salen de `ci/gates-g0-g2`. En un `pull_request`, GitHub
   ejecuta el workflow de la rama del PR.
4. **G3 antes de fusionar CODEOWNERS.** GitHub solo aplica «Require review from Code Owners» con
   el `CODEOWNERS` que hay en `main`. Hasta fusionar el PR #27, G3 se apoya en la aprobación
   obligatoria, que es lo que bloquea en la E14b.

### Qué hice (Parte J)
- **Cambio de revisor:** desde el PR #27 mi revisor es `pablohoyoss`, no Irene. Le invité como
  colaborador con permiso de escritura, porque sin él su aprobación no cuenta para el ruleset.
  Le puse en `CODEOWNERS` y en la RACI del plan (§3).
- **Fusiones en orden:** el plan (#15) y la corrección de seguridad (#32) se fusionaron con su
  aprobación, uno detrás de otro (ver el bloqueo 2).
- **Cierre del plan v0.1:**
  - En §7, G0 a G3 pasan a «Implantado», cada uno con su check o archivo y sus evidencias.
  - En §12, la columna v1.0.0 sale de lo que mide hoy `main`:
    - V(G) máxima: 8.
    - Pruebas: 73, con un 99,7 % de cobertura de `src/`.
    - Vulnerabilidades: 0, con calificación de seguridad A.
    - Ratio de deuda: 0,0 % (A).
    - Contratos de arquitectura: 3 de 3.
    - Commits con Conventional Commits: 17 de 28.
  - `pyproject.toml` pasa a la versión 1.0.0.
- **Release v1.0.0** sobre `c5950fc`, con las notas generadas a partir de los 14 PR fusionados
  (todos con título en Conventional Commits).
  - Lleva adjunto `evidencias-lab2-E049.tar.gz` (25 archivos) y su suma SHA-256,
    `d0373fa8d56d9cb40cd26eedb4b7116b34cdf59527ec101199f44a21a55f26be`.
  - La E15 lo comprueba con `gh release view`. El paquete no incluye la E15, que se guarda
    después.
- **`INDICE.md`:** cada evidencia enlaza el PR que la añadió, la ejecución del pipeline o la
  Release.

### Qué me bloqueó y cómo lo resolví (Parte J)
1. **G2 en rojo en `main` justo después de fusionar los gates.** El primer análisis de `main`
   desde el pipeline encontró un blocker, `secrets:S6698`: la URL de PostgreSQL de desarrollo,
   con la contraseña, era el valor por defecto de `DATABASE_URL` en `api/app.py`.
   - **Por qué ningún PR lo vio:** había entrado con la refactorización (#19), antes de que G2
     existiera. Un PR solo analiza su propio código nuevo.
   - **La corrección (Issue #31, PR #32):** la URL se lee solo del entorno, y sin ella la API no
     arranca. Una prueba unitaria lo comprueba.
   - **La pregunta del revisor:** ¿no habría que cambiar la contraseña, si sigue en el historial?
     No hace falta. Es una credencial ficticia de desarrollo, publicada a propósito en
     `compose.yaml` y en el workflow, y ningún entorno real la usa. El riesgo era que el código
     la usara por defecto.
2. **Cada fusión anula la aprobación de los demás PR abiertos.** Con «rama al día» y «aprobación
   del último push», al fusionar un PR hay que poner al día los otros, y ese push anula su
   aprobación.
   - Ya me pasó con el #15: el cambio de la RACI anuló la aprobación que el revisor acababa de
     dar.
   - Desde entonces, aviso al revisor del orden en que aprobar, para que cada PR se apruebe una
     sola vez.
3. **Las líneas de código no son comparables con la línea base.** El análisis en CI cuenta solo
   `src/` (389 líneas), porque las pruebas van aparte en `sonar.tests`. El análisis automático de
   la Parte C contaba también las pruebas, los scripts y el Dockerfile (431 líneas). Lo dejo
   anotado en §12.
