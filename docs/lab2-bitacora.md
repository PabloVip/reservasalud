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

## Sesión 3 (Partes G y H)

## Sesión 4 (Partes I y J)

Prueba de fuego de G3: esta línea llega en un PR que se intenta fusionar sin aprobación.
