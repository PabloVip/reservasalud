"""Entidades y reglas de negocio de las citas."""

from dataclasses import dataclass, replace
from datetime import datetime, time, timedelta

from citas_api.dominio.errores import DatosNoValidos, OperacionNoPermitida

DURACIONES = {"cardiologia": 45, "dermatologia": 30, "medicina_general": 30}
APERTURA = time(8, 0)
ULTIMO_INICIO = time(19, 30)
PASO_MINUTOS = 15
ANTELACION_CANCELAR = timedelta(hours=24)


@dataclass(frozen=True)
class Profesional:
    id: int
    nombre: str
    especialidad: str


@dataclass(frozen=True)
class Cita:
    id: int | None
    profesional: Profesional
    paciente: str
    telefono: str
    especialidad: str
    inicio: datetime
    fin: datetime
    estado: str = "activa"

    def cancelada(self) -> "Cita":
        return replace(self, estado="cancelada")


def normalizar_telefono(telefono: str) -> str:
    tel = telefono.replace(" ", "")
    if not tel.lstrip("+").isdigit() or len(tel.lstrip("+")) < 9:
        raise DatosNoValidos("Teléfono no válido")
    return tel


def validar_solicitud(
    paciente: str, telefono: str, especialidad: str, inicio_texto: str, ahora: datetime
) -> tuple[str, datetime, datetime]:
    """Aplica las reglas de la reserva en el mismo orden que el sistema heredado.

    Devuelve el teléfono normalizado y el intervalo [inicio, fin) de la cita.
    """
    if especialidad not in DURACIONES:
        raise DatosNoValidos("Especialidad desconocida")
    if not paciente or not telefono:
        raise DatosNoValidos("Faltan datos del paciente")
    tel = normalizar_telefono(telefono)
    try:
        inicio = datetime.fromisoformat(inicio_texto)
    except ValueError as exc:
        raise DatosNoValidos("Fecha no válida") from exc
    if inicio < ahora:
        raise DatosNoValidos("No se puede reservar en el pasado")
    if inicio.weekday() >= 5:
        raise DatosNoValidos("La consulta no abre en fin de semana")
    if inicio.minute % PASO_MINUTOS != 0 or inicio.second != 0:
        raise DatosNoValidos("Las citas empiezan cada 15 minutos")
    if inicio.time() < APERTURA or inicio.time() > ULTIMO_INICIO:
        raise DatosNoValidos("Fuera del horario de consulta")
    return tel, inicio, inicio + timedelta(minutes=DURACIONES[especialidad])


def comprobar_cancelable(cita: Cita, ahora: datetime) -> None:
    if cita.estado != "activa":
        raise OperacionNoPermitida("La cita ya estaba cancelada")
    if cita.inicio < ahora:
        raise OperacionNoPermitida("La cita ya ha pasado")
    if cita.inicio - ahora < ANTELACION_CANCELAR:
        raise OperacionNoPermitida("Solo se puede cancelar con 24 horas de antelación")


def resumen_de_agenda(citas: list[Cita]) -> dict[str, dict[str, int]]:
    """Cuenta, por especialidad, las citas activas y canceladas y los minutos reservados.

    Prueba de fuego de G2: función nueva SIN ninguna prueba que la ejecute.
    """
    resumen: dict[str, dict[str, int]] = {}
    for cita in citas:
        fila = resumen.setdefault(
            cita.especialidad,
            {"activas": 0, "canceladas": 0, "minutos": 0, "primera_hora": 24, "ultima_hora": 0},
        )
        if cita.estado == "cancelada":
            fila["canceladas"] += 1
            continue
        fila["activas"] += 1
        minutos = int((cita.fin - cita.inicio).total_seconds() // 60)
        fila["minutos"] += minutos
        fila["primera_hora"] = min(fila["primera_hora"], cita.inicio.hour)
        fila["ultima_hora"] = max(fila["ultima_hora"], cita.fin.hour)
    for especialidad, fila in resumen.items():
        if fila["activas"] == 0:
            fila["primera_hora"] = 0
        total = fila["activas"] + fila["canceladas"]
        fila["porcentaje_canceladas"] = round(100 * fila["canceladas"] / total) if total else 0
        resumen[especialidad] = fila
    return resumen
