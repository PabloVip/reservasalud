# Revisión estructural de `servicio_citas.py` (Parte F)

Archivo revisado: `src/citas_api/servicio_citas.py` en la etiqueta `lab2-inicio` (commit `245e606`),
es decir, la versión heredada **antes** de corregir la inyección SQL. Los números de línea se
refieren a esa versión (`git show lab2-inicio:src/citas_api/servicio_citas.py`).

Referencias: Tema 2, §2.2 (Conventional Comments, págs. 34 a 36) y §2.5 (code smells, págs. 91 a
93; SOLID, págs. 94 a 99). Las mediciones de V(G), hotspot y bus factor son las de la Parte C
(evidencia E5).

## F.1 · Revisión propia con SOLID y code smells

| Smell o principio | Dónde (línea) | Severidad | Comentario con Conventional Comments |
|---|---|---|---|
| **SRP** | `ServicioCitas`, l. 29–201 | Alta | **issue (blocking):** la clase valida la solicitud, persiste en PostgreSQL, decide qué profesional atiende, envía el SMS y decide el código HTTP de cada error. Son cinco motivos distintos para cambiar en una sola clase, y por eso concentra 10 de los cambios del historial (hotspot de la Parte C). Propongo separar dominio (reglas), casos de uso (orquestación) y adaptadores (PostgreSQL, SMTP, reloj), como decide la ADR-0001. |
| **DIP** | `__init__` l. 30–38 (`create_engine`), l. 131 y 172 (`smtplib.SMTP`), l. 80, 153 y 155 (`datetime.now()`) | Alta | **issue (blocking):** la clase crea ella misma sus tres dependencias externas, así que ninguna se puede sustituir en una prueba. Consecuencia medida: la regla de las 24 horas de `cancelar` no se pudo caracterizar de forma determinista en el Paso E.4. Propuesta: puertos `RepositorioCitas`, `Notificador` y `Reloj` (Protocol) inyectados por el constructor, y una raíz de composición que elija los adaptadores. |
| **Capa de negocio que conoce HTTP** (dependencia de framework) | l. 12 (`from fastapi import HTTPException`) y todos los `raise HTTPException` (l. 70–87, 111, 150–157) | Alta | **issue (blocking):** la lógica de negocio decide que un hueco ocupado es un 409 y una fecha mala un 422. No se puede reutilizar desde un job o probar sin FastAPI. Propuesta: errores de dominio (`DatosNoValidos`, `SinDisponibilidad`, `CitaNoEncontrada`, `OperacionNoPermitida`) y un único traductor a HTTP en la capa `api`. |
| **OCP · dos fuentes de verdad** para la duración | `DURACIONES` l. 15 frente al `if/else` de l. 88–91 | Media | **issue (non-blocking):** `/especialidades` anuncia la duración leyendo `DURACIONES`, pero `reservar` la calcula con un `if esp == "cardiologia"`. Si mañana se añade `"neurologia": 60` al diccionario, la API anunciará 60 minutos y reservará 30, sin ningún error. Propuesta: `fin = inicio + timedelta(minutes=DURACIONES[esp])` y una sola fuente. |
| **DRY · código duplicado** y gestión de recursos | Envío del SMS en l. 121–133 y 163–174 | Media | **suggestion (non-blocking):** la construcción del correo (remitente, destinatario `…@sms.reservasalud.test`) y la conexión SMTP están copiadas en `reservar` y `cancelar`. Además, si `send_message` lanza una excepción, `s.quit()` no se ejecuta y la conexión queda abierta. Propuesta: un único adaptador `NotificadorSMTP.enviar(telefono, asunto, texto)` que use `with smtplib.SMTP(...) as smtp:`. |
| **Método largo · complejidad** | `reservar`, l. 67–141, V(G) = 13 | Media | **suggestion (non-blocking):** 12 decisiones en un solo método (Ruff C901), con la validación, la asignación y el envío mezclados. Hacen falta al menos 13 casos para recorrer sus caminos básicos. Propuesta: extraer la validación a una función pura `validar_solicitud(…, ahora)` y la asignación al caso de uso. |
| **Seguridad · CWE-89** | `historial`, l. 179–184 | Crítica | **issue (blocking):** el teléfono de la URL se mete en el SQL con un f-string. Con `x'OR'1'='1` se leen las citas de todos los pacientes, y con un tabulador como separador se pueden apilar sentencias (`;SELECT pg_sleep(3)` tarda 3 s). Corregido en el PR `fix(seguridad)` con prueba en rojo y en verde (E7a, E7b) y protegido por la regla propia de Semgrep (G1). |
| **Números mágicos** | l. 84 (`15`), l. 86 (`time(8, 0)`, `time(19, 30)`), l. 155 (`timedelta(hours=24)`) | Baja | **nitpick (non-blocking):** las reglas del horario y de la cancelación están escritas como literales. Propuesta: constantes con nombre (`APERTURA`, `ULTIMO_INICIO`, `PASO_MINUTOS`, `ANTELACION_CANCELAR`) en el dominio. |
| **Obsesión por primitivos** | parámetro `datos` (dict) de `reservar`, l. 67–77 | Baja | **thought (non-blocking):** el servicio recibe un `dict` sin tipo y lee sus campos con `.get()`. Pydantic ya valida el tipo en `main.py`, pero el servicio no lo sabe. Pasar argumentos con nombre (`paciente`, `telefono`, …) haría el contrato explícito. |

## F.2 · Segunda revisión, hecha por una IA

Respuesta íntegra en [`docs/evidencias/lab2/E8_revision-ia.md`](evidencias/lab2/E8_revision-ia.md),
con la instrucción de la guía copiada literalmente. Se hizo por chat, no en un PR.

## F.3 · Auditoría de la revisión de la IA

Cada clasificación lleva la prueba que la sostiene. Las ejecuciones con `curl` se hicieron contra la
API **heredada** (imagen construida desde `lab2-inicio`) en local, con datos ficticios.

| # | Comentario de la IA (resumido) | Clasificación | Prueba que lo demuestra |
|---|---|---|---|
| 1 | Punto 1: inyección SQL en `historial` (l. 182); con `x'OR'1'='1` se leen las citas de todos | **Correcto** | `curl "localhost:18000/pacientes/x'OR'1'='1/citas"` devuelve las citas de otros pacientes. `test_historial_no_es_vulnerable_a_inyeccion_sql` falla antes de la corrección (E7a) y pasa después (E7b). |
| 2 | Punto 1: «con `/**/` en lugar de espacios también se puede extraer información mediante `UNION`» | **Alucinación** | En esta API el teléfono viaja en la **ruta**, y `/` separa segmentos: `curl "localhost:18000/pacientes/x';SELECT/**/pg_sleep(3);--/citas"` devuelve `{"detail":"Not Found"}` (404) en 12 ms, sin llegar al SQL. El ataque real usa un tabulador (`%09`): `x';SELECT%09pg_sleep(3);--` tarda 3,02 s. La IA acierta en que quitar espacios no protege, pero la técnica que describe no funciona aquí y no detecta que se pueden **apilar sentencias**, que es lo que sube la severidad a crítica. |
| 3 | Punto 3: la disponibilidad se compara solo por `inicio = :i`; dos citas solapadas van al mismo profesional | **Correcto** | `test_cardiologia_10_00_y_10_15_van_a_la_misma_profesional_aunque_se_solapan` (caracterización) lo fija; Issue #6. `dominio/agenda.py::solapa` conserva la misma regla. |
| 4 | Punto 4: condición de carrera entre comprobar e insertar (TOCTOU) | **Correcto** | 10 reservas simultáneas de dermatología al mismo hueco (`xargs -P 10 curl …`): 3 respuestas 201 y 7 409, con **solo dos dermatólogos**. En la base de datos, la Dra. Elena Vidal queda con 2 citas activas a las 12:00. |
| 5 | Punto 5: si `send_message` falla, `s.quit()` no se ejecuta | **Correcto** | Lectura de l. 131–133: no hay `try/finally` ni `with`. El adaptador nuevo `NotificadorSMTP` usa `with smtplib.SMTP(...)`. |
| 6 | Punto 9: duración duplicada; una especialidad de 60 min recibiría 30 | **Correcto** | l. 88–91 no leen `DURACIONES` (l. 15). Tras la refactorización, `validar_solicitud` usa solo `DURACIONES[especialidad]` y la caracterización de duraciones sigue en verde (E9). |
| 7 | Punto 10: una cardiología a las 19:30 termina a las 20:15 | **Correcto** (lo de los festivos, **discutible**: no hay requisito) | `test_cardiologia_a_las_19_30_termina_a_las_20_15_y_se_acepta`; Issue #7. |
| 8 | Punto 11: una fecha con zona horaria provoca `TypeError` y un 500 | **Correcto** | `POST /citas` con `"inicio": "2026-12-24T09:00:00+01:00"` responde `Internal Server Error` (HTTP 500). |
| 9 | Punto 12: «si `telefono` o `inicio` llegan como número, `.replace` y `fromisoformat` lanzan `AttributeError`/`TypeError` y la API responde 500» | **Alucinación** | El error que describe no se produce: `main.py` declara `SolicitudCita` con Pydantic (`telefono: str`, `inicio: str`) y FastAPI rechaza la petición antes de llegar al servicio. `POST /citas` con `"telefono": 600111222` responde **422** `string_type` («Input should be a valid string»); lo mismo con `"inicio": 20261210`. La IA solo vio un archivo y supuso lo que no estaba en él. |
| 10 | Punto 12: `lstrip("+")` acepta `"+++600111222"` | **Correcto** | `POST /citas` con `"telefono": "+++600111222"` responde 201. |
| 11 | Punto 13: `+34600111222` y `600111222` son el mismo paciente pero el historial no los relaciona | **Correcto** | `test_historial_no_normaliza_el_prefijo` (caracterización) fija que el historial de `600111222` sale vacío. |
| 12 | Baja: no se comprueban los microsegundos (l. 84) | **Correcto** | `POST /citas` con `"inicio": "…T09:30:00.500000"` responde 201 y la cita termina a las `10:00:00.500000`. |
| 13 | Punto 2: sin control de acceso; cualquiera cancela citas ajenas con IDs secuenciales | **Correcto** (fuera del alcance del Lab 2) | `curl -X DELETE localhost:18000/citas/2` sin credenciales responde 204. El servicio no tiene modelo de identidad; se registra como riesgo en el plan de ACS (§13). |
| 14 | Baja: «la comprobación de 24 h ya cubre las citas pasadas»; quitar la de `inicio < now` | **Discutible** | Lógicamente rechazaría igual, pero con **otro mensaje** («Solo se puede cancelar con 24 horas de antelación» en vez de «La cita ya ha pasado»): cambia un comportamiento observable. `test_cancelar_cita_pasada_lanza_operacion_no_permitida` (unitaria) se pondría en rojo. |
| 15 | Punto 15: credenciales por defecto en el código (l. 33) | **Discutible** | Son las de desarrollo de `compose.yaml` y Gitleaks no las marca (G0 pasa). El argumento de «fallar si falta `DATABASE_URL` en producción» es razonable, pero el riesgo depende del despliegue (Lab 4). |
| 16 | Baja: líneas 63, 95 y 146 superan «PEP 8 / Black (≤ 88 caracteres)» | **Discutible** | PEP 8 recomienda 79 y Black usa 88, pero este proyecto fija `line-length = 100` en `pyproject.toml`, y `ruff check src` solo informa del B904 (E5). Es una convención de equipo, no un error. |
| 17 | Baja: B904 en l. 79 (`raise … from`) | **Correcto** | Es el único hallazgo de `ruff check src` en la Parte C (E5). `dominio/modelos.py` usa `raise DatosNoValidos(...) from exc`. |
| 18 | Punto 17: consultas N+1 en `historial` | **Correcto** (no se corrige ahora) | l. 186–190: una consulta por cita. El adaptador `RepositorioCitasSQL.historial` la conserva a propósito: se está refactorizando, no optimizando, y aún no hay datos que digan que es un problema (Lab 5). |

**Distribución:** 13 correctos (2 con un matiz fuera de alcance), 3 discutibles y 2 alucinaciones.

## Comparación de las dos revisiones

- **Lo que encontré yo y la IA no vio:** que con un tabulador se apilan sentencias SQL (la IA
  propone una técnica, `/**/`, que aquí devuelve 404); que el orden de las validaciones es
  observable (con dos errores, el mensaje es el del primero:
  `test_con_dos_errores_gana_la_primera_validacion`), y que por eso la refactorización tenía que
  conservarlo; y los números mágicos del horario.
- **Lo que vio la IA y yo no:** la condición de carrera (comprobada: 3 citas para 2 dermatólogos),
  el 500 con fechas con zona horaria, los microsegundos, el `+++` en el teléfono y la falta de
  control de acceso. Son hallazgos reales y van al plan de ACS como riesgos o Issues.
- **¿Detectó la inyección SQL?** Sí, como primer punto y con gravedad alta. Pero la explotación
  que describe no funciona en esta API, y no ve el apilamiento de sentencias, que es lo que la
  convierte en crítica (CVSS 9.8 en el advisory `GHSA-2976-m4p6-vmmw`).
- **Coste de comprobarla sin las pruebas de caracterización:** 7 de los 18 comentarios se
  confirmaron o desmintieron con una prueba que ya existía y se ejecuta en segundos (puntos 1, 3,
  6, 7, 11, 14 y 17). Sin la red de seguridad habría tenido que reproducir cada uno a mano con
  `curl`, reiniciar la base de datos entre intentos y leer el código para saber qué mensaje
  esperar. Mi estimación es de unas 2 a 3 horas, frente a unos 40 minutos con las pruebas. Y,
  sobre todo, sin ellas no podría aceptar con seguridad ninguna de sus propuestas de cambio.
