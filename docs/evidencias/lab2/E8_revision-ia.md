Herramienta: Claude Code (subagente «general-purpose», modelo Claude Opus 5.5) · Fecha: 2026-12-03 · Medio: chat (sesión de terminal), no en un PR

- **Instrucción** (la del Paso F.2, literal): «Actúa como revisor senior de código Python. Revisa este archivo como si fuera un Pull Request. Para cada problema indica: línea, principio o regla que incumple, gravedad (alta, media, baja) y una propuesta concreta de cambio. Incluye diseño (SOLID), seguridad, pruebas y estilo.»
- **Archivo revisado:** `src/citas_api/servicio_citas.py` en la etiqueta `lab2-inicio` (commit `245e606`), antes de corregir la inyección SQL. Solo ese archivo.
- **Auditoría:** tabla F.3 de [`docs/revision-estructural.md`](../../revision-estructural.md).

---

## Respuesta íntegra del asistente

# Revisión de PR: `servicio_citas.py`

**Veredicto: cambios solicitados.** El archivo tiene una inyección SQL explotable y ningún control de acceso sobre datos de salud. Además permite dobles reservas por dos causas: compara solo la hora de inicio y no protege la reserva frente a peticiones simultáneas. El diseño, una sola clase atada a FastAPI, PostgreSQL, SMTP y al reloj del sistema, impide escribir pruebas. Por eso «nadie se atreve a tocarlo».

---

## Gravedad ALTA

### 1. Inyección SQL en `historial`
- **Línea:** 182
- **Regla:** OWASP A03 Injection / CWE-89. Nunca se interpola entrada del usuario en SQL.
- **Problema:** `f" WHERE telefono = '{tel}'"`. Quitar espacios no protege. Con `telefono = "x'OR'1'='1"` la consulta devuelve las citas de todos los pacientes. Con `/**/` en lugar de espacios también se puede extraer información mediante `UNION`.
- **Propuesta:**
  ```python
  text("SELECT ... FROM citas WHERE telefono = :tel ORDER BY inicio"), {"tel": tel}
  ```
  Validar y normalizar el teléfono igual que en `reservar` (punto 14) y añadir una prueba de regresión con esa misma carga.

### 2. Sin control de acceso en `cancelar` e `historial` (IDOR)
- **Líneas:** 143–161 y 176–201
- **Regla:** OWASP A01 Broken Access Control. RGPD art. 9 (datos de salud) y art. 32.
- **Problema:** quien conozca un teléfono obtiene el historial médico: especialidades, fechas y profesionales. Cualquiera puede cancelar citas ajenas recorriendo IDs secuenciales. Son `SERIAL` y el propio SMS los revela como «Ref.».
- **Propuesta:** que los métodos reciban la identidad autenticada y filtren por ella, por ejemplo `UPDATE citas SET estado='cancelada' WHERE id=:id AND paciente_id=:pid ...`. Usar un identificador público no adivinable, como un UUID o un token, en lugar del `id`. Si el modelo de acceso es «por teléfono», exigir verificación con código OTP.

### 3. Disponibilidad comprobada por igualdad exacta: dobles reservas
- **Líneas:** 100–106
- **Regla:** corrección funcional. Incumple el invariante de dominio «un profesional no tiene citas solapadas».
- **Problema:** solo se compara `inicio = :i`. Todas las duraciones superan los 15 minutos del intervalo entre huecos. Una cita de 10:00 a 10:30 no impide reservar otra a las 10:15 con el mismo profesional, y en cardiología, de 45 minutos, tampoco a las 10:30.
- **Propuesta:** comprobar el solapamiento:
  ```sql
  SELECT 1 FROM citas
  WHERE profesional_id = :p AND estado = 'activa'
    AND inicio < :fin AND fin > :inicio
  ```

### 4. Condición de carrera entre comprobar e insertar
- **Líneas:** 93–119
- **Regla:** atomicidad e integridad (TOCTOU, CWE-367).
- **Problema:** con `READ COMMITTED`, dos peticiones simultáneas ven libre al mismo profesional y las dos insertan.
- **Propuesta:** hacer que la base de datos garantice el invariante:
  ```sql
  CREATE EXTENSION IF NOT EXISTS btree_gist;
  ALTER TABLE citas ADD CONSTRAINT citas_sin_solape
    EXCLUDE USING gist (profesional_id WITH =, tsrange(inicio, fin) WITH &&)
    WHERE (estado = 'activa');
  ```
  Insertar dentro de `conn.begin_nested()` (savepoint). Si salta `IntegrityError`, probar con el siguiente profesional y, si no queda ninguno, responder 409. Como alternativa, `SELECT ... FOR UPDATE` sobre la fila del profesional.

### 5. Envío del SMS síncrono, sin control de errores y fuera de la transacción
- **Líneas:** 121–133 y 163–174
- **Regla:** fiabilidad y consistencia. Gestión de recursos.
- **Problema:** si el SMTP falla o agota el timeout de 10 s, la cita ya está guardada pero el cliente recibe un 500. Si reintenta, crea una cita duplicada; en una cancelación, cree que no se ha cancelado. Además, si `send_message` lanza una excepción, `s.quit()` no se ejecuta y la conexión queda abierta.
- **Propuesta:** inyectar un `Notificador` y enviar en segundo plano: `BackgroundTasks`, una cola o el patrón *outbox*. Como mínimo:
  ```python
  try:
      with smtplib.SMTP(host, port, timeout=10) as s:
          s.send_message(msg)
  except (smtplib.SMTPException, OSError):
      logger.exception("No se pudo notificar la cita %s", cita_id)
  ```

### 6. Código no testeable y sin pruebas
- **Líneas:** 30–38 (constructor), 80/153/155 (`datetime.now()`), 131/172 (`smtplib.SMTP`)
- **Regla:** DIP / testabilidad.
- **Problema:** crear la clase conecta con PostgreSQL, ejecuta DDL e inserta datos. El reloj y el SMTP están fijados en el código, así que no se puede probar ninguna regla de negocio de forma aislada.
- **Propuesta:** inyectar las dependencias y crear el engine una sola vez al arrancar la aplicación (*lifespan*), entregándolo con `Depends`:
  ```python
  class ServicioCitas:
      def __init__(self, repo: RepositorioCitas, notificador: Notificador,
                   reloj: Callable[[], datetime]) -> None: ...
  ```
  La batería de pruebas mínima está al final.

---

## Gravedad MEDIA

### 7. SRP: `reservar` hace demasiadas cosas
- **Líneas:** 67–141
- **Regla:** SRP (SOLID).
- **Problema:** un mismo método valida la entrada, aplica las reglas de horario, elige profesional, escribe SQL, compone y envía el SMS y serializa la respuesta.
- **Propuesta:** separar en `SolicitudCita` (Pydantic, formato de la entrada), `PoliticaHorario` (reglas de negocio), `AsignadorProfesional` (estrategia), `RepositorioCitas` (SQL) y `Notificador`. `ServicioCitas` solo coordina.

### 8. El dominio lanza excepciones de FastAPI
- **Líneas:** 12 y todos los `raise HTTPException` (70–87, 111, 150–157)
- **Regla:** DIP / arquitectura por capas.
- **Problema:** la lógica de negocio depende del framework web y decide códigos HTTP. No se puede reutilizar desde un job, un CLI o una prueba sin FastAPI.
- **Propuesta:** crear excepciones de dominio (`DatosInvalidos`, `SinDisponibilidad`, `CitaNoEncontrada`, `CancelacionFueraDePlazo`) y traducirlas a 422/409/404 con `@app.exception_handler` en la capa API.

### 9. Duración duplicada con un `if` por especialidad
- **Líneas:** 88–91 frente a 15
- **Regla:** DRY y OCP.
- **Problema:** existe `DURACIONES`, pero el código lo ignora. Una especialidad nueva de 60 minutos obtendría 30 minutos sin dar ningún error.
- **Propuesta:** `fin = inicio + timedelta(minutes=DURACIONES[esp])`.

### 10. Una cita puede terminar después del cierre
- **Línea:** 86
- **Regla:** corrección de una regla de negocio. Números mágicos.
- **Problema:** solo se valida el inicio, así que una cardiología a las 19:30 termina a las 20:15. Tampoco se tienen en cuenta los festivos (línea 82).
- **Propuesta:** definir las constantes `APERTURA = time(8)` y `CIERRE = time(20)` (confirmar la hora con negocio) y validar `inicio.time() >= APERTURA and fin.time() <= CIERRE` después de calcular `fin`.

### 11. Fechas sin zona horaria
- **Líneas:** 77, 80, 153 y 155; esquema en 55–56 (`TIMESTAMP`)
- **Regla:** corrección. Manejo de errores.
- **Problema:** `fromisoformat("2026-12-10T10:00+01:00")` devuelve un datetime con zona. Compararlo con `datetime.now()`, que no la tiene, lanza `TypeError` y la API responde 500. El resultado depende además de la zona del servidor (UTC en un contenedor frente a Madrid) y del cambio de hora.
- **Propuesta:** usar `TIMESTAMPTZ` y `ZoneInfo("Europe/Madrid")`. Normalizar la entrada: rechazar fechas sin zona o asumir la de la clínica. Usar el reloj inyectado.

### 12. Validación manual y frágil de la entrada
- **Líneas:** 67–79 (sobre todo 73–75)
- **Regla:** validar la entrada en el borde del sistema (OWASP ASVS V5).
- **Problema:** `datos` es un `dict` sin tipo. Si `telefono` o `inicio` llegan como número, `.replace` y `fromisoformat` lanzan `AttributeError` o `TypeError` y la API responde 500. `lstrip("+")` acepta `"+++600111222"`. No hay longitud máxima para el teléfono ni para `paciente`.
- **Propuesta:**
  ```python
  class SolicitudCita(BaseModel):
      especialidad: Especialidad                     # StrEnum
      paciente: Annotated[str, StringConstraints(strip_whitespace=True,
                                                 min_length=1, max_length=120)]
      telefono: str
      inicio: datetime

      @field_validator("telefono")
      @classmethod
      def _tel(cls, v: str) -> str:
          return normalizar_telefono(v)              # E.164 o ValueError
  ```

### 13. Normalización del teléfono incoherente y duplicada
- **Líneas:** 73, 124, 165 y 177
- **Regla:** DRY. Integridad de datos.
- **Problema:** se guarda lo que escriba el usuario, con o sin `+34`, y `historial` busca por igualdad exacta. `+34600111222` y `600111222` son el mismo paciente, pero la búsqueda no los relaciona.
- **Propuesta:** una única función `normalizar_telefono()` que devuelva E.164 (por ejemplo con la librería `phonenumbers`), usada al guardar, al consultar y al enviar el SMS.

### 14. Datos de salud en el SMS y SMTP sin cifrar
- **Líneas:** 127 y 168 (contenido), 131 y 172 (conexión), 123–124 y 164–165 (direcciones fijas en el código)
- **Regla:** RGPD art. 5.1.c (minimización) y art. 9. OWASP A02.
- **Problema:** el texto incluye la especialidad, por ejemplo «cardiologia». Pasa por la pasarela y queda en el móvil, a la vista de terceros. La conexión SMTP no usa TLS ni autenticación.
- **Propuesta:** un mensaje mínimo como «Tiene una cita el 10/12 a las 10:00. Ref. X». Usar `s.starttls()` y `s.login()` si la pasarela no es local. Llevar el remitente y el dominio a la configuración.

### 15. Credenciales por defecto en el código
- **Línea:** 33 (también 36–37)
- **Regla:** CWE-798 (credenciales en el código). 12-factor, la configuración va en el entorno.
- **Problema:** si falta `DATABASE_URL` en producción, la aplicación arranca en silencio con un usuario y una contraseña conocidos, que además quedan en el repositorio.
- **Propuesta:** fallar al arrancar con `os.environ["DATABASE_URL"]`, o usar `pydantic-settings` con un campo obligatorio de tipo `SecretStr`. Rotar la contraseña si coincide con alguna real.

### 16. Esquema creado al arrancar y datos semilla en el código
- **Líneas:** 38, 40–65 y 17–26
- **Regla:** SRP. Gestión del esquema con migraciones.
- **Problema:** cada instancia ejecuta DDL. `CREATE TABLE IF NOT EXISTS` no detecta un esquema desactualizado y no permite añadir la restricción del punto 4 ni índices. La plantilla de profesionales vive en el código.
- **Propuesta:** gestionar el esquema, los índices y la restricción con Alembic. Cargar los datos semilla con una migración de datos o un script de administración. Quitar `crear_tablas()` del constructor.

### 17. Consultas N+1 en `historial`
- **Líneas:** 186–190
- **Regla:** eficiencia.
- **Propuesta:**
  ```sql
  SELECT c.id, p.nombre AS profesional, c.especialidad, c.inicio, c.fin, c.estado
  FROM citas c JOIN profesionales p ON p.id = c.profesional_id
  WHERE c.telefono = :tel ORDER BY c.inicio
  ```

---

## Gravedad BAJA

| Línea(s) | Regla | Propuesta |
|---|---|---|
| 145–161 | Atomicidad | La cancelación hace SELECT y luego UPDATE sin bloqueo, así que dos peticiones simultáneas envían dos SMS. Usar `SELECT ... FOR UPDATE`, o `UPDATE ... WHERE id=:id AND estado='activa' AND inicio > :limite RETURNING ...` y decidir el error si no devuelve ninguna fila. |
| 49–58 | Rendimiento | Faltan índices en `citas(profesional_id, inicio)` y `citas(telefono)`. Crearlos en una migración. |
| 56, 103, 151, 160 | Cadenas mágicas | Usar un `Enum` `EstadoCita` y `CHECK (estado IN ('activa','cancelada'))`. El mensaje de la 152 da por hecho que solo existen esos dos estados. |
| 95, 99–109 | OCP | Siempre se elige el profesional con el `id` más bajo, así que la carga queda desequilibrada. Sacar la elección a una estrategia `AsignadorProfesional` (round-robin o el de menor carga). |
| 153–155 | Simplicidad | La comprobación de 24 h ya cubre las citas pasadas, y `datetime.now()` se llama dos veces. Tomar `ahora = self.reloj()` una sola vez. |
| 79 | Encadenamiento de excepciones (ruff B904) | `raise ... from None`, o `from e`. |
| 84 | Validación incompleta | No se comprueban los microsegundos. Usar `if inicio != inicio.replace(second=0, microsecond=0) or inicio.minute % 15:`. |
| 122–133 frente a 163–174 | DRY | El SMS se construye y se envía con código duplicado. Unificar en `self.notificador.enviar(tel, texto)`. |
| 127–129, 168–170 | Estilo | Sustituir la concatenación con `+` por f-strings o una plantilla compartida. |
| 59, 99, 131, 186; parámetro `datos` | Nombres descriptivos (PEP 8) | Renombrar `n`, `p`, `s` y `f` (este último se confunde con `fin`) por `total`, `profesional`, `smtp` y `fila`, y `datos` por `solicitud`. |
| Todos los métodos | Tipado y documentación | Añadir type hints y docstrings. Devolver un DTO (`CitaDTO` como dataclass o modelo Pydantic) en lugar de un `dict` sin esquema. |
| 63, 95, 146 | PEP 8 / Black (≤ 88 caracteres) | Ejecutar `ruff check` y `ruff format` en CI. |
| 1–5 | Documentación | El docstring cuenta una anécdota en lugar de describir el módulo. Llevar el contexto a un ADR o issue y la versión al paquete. |
| Clase completa | ISP | Separar los casos de uso `ReservarCita`, `CancelarCita` y `ConsultarHistorial` para que cada endpoint dependa solo de lo que usa. LSP no aplica porque no hay herencia. |
| 112–119, 159–161 | Trazabilidad | No hay logging ni auditoría de reservas y cancelaciones, algo importante en sanidad. Registrar el evento sin datos personales. |

---

## Pruebas que deberían acompañar este PR

**Unitarias** (repositorio y notificador falsos, reloj fijo):
- Validación: especialidad desconocida; teléfonos `"+++600111222"`, con letras o de 8 dígitos; fecha no ISO; `telefono` o `inicio` de tipo no `str`; fecha con zona y sin zona.
- Horario: 07:45 rechazada, 08:00 aceptada; cardiología a las 19:15 (termina a las 20:00) aceptada y a las 19:30 rechazada tras la corrección; sábado, domingo, 10:10 y fechas pasadas rechazadas.
- Asignación: un solapamiento parcial (10:00 y 10:15 con el mismo profesional) pasa al siguiente profesional; con todos ocupados se lanza `SinDisponibilidad`.
- Cancelación: inexistente, ya cancelada, con menos de 24 h, con exactamente 24 h (frontera) y pasada.
- Si el notificador falla, la cita queda creada, el error se registra y no se responde 500.

**De integración** (PostgreSQL real con testcontainers):
- `historial("x'OR'1'='1")` devuelve `[]`.
- N reservas simultáneas al mismo hueco producen como mucho tantas citas como profesionales libres.
- Reservar con `+34 600 111 222` y consultar con `600111222` devuelve la cita.
- Un paciente no puede ver ni cancelar las citas de otro.

## Orden de trabajo sugerido
1. **Hotfix inmediato:** puntos 1 y 15, con su prueba de regresión.
2. Pruebas de caracterización del comportamiento actual antes de refactorizar.
3. Puntos 3, 4, 10 y 16: solapamiento, restricción y horario, con migraciones Alembic.
4. Puntos 2, 5–8 y 11–14: autorización, notificador desacoplado, inyección de dependencias y capas, y validación con Pydantic.
