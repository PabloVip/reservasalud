"""Pruebas unitarias de los casos de uso: sin base de datos, sin red, sin reloj real."""

from datetime import datetime, timedelta

import pytest

from citas_api.aplicacion.citas import CancelarCita, ConsultarHistorial, ReservarCita
from citas_api.dominio.errores import (
    CitaNoEncontrada,
    DatosNoValidos,
    OperacionNoPermitida,
    SinDisponibilidad,
)
from tests.unit.dobles import NotificadorEspia, RelojFijo, RepositorioEnMemoria

AHORA = datetime(2026, 11, 23, 9, 0)  # lunes
LUNES_10 = "2026-11-30T10:00:00"
INICIO_LUNES_10 = datetime(2026, 11, 30, 10, 0)


@pytest.fixture
def repo():
    return RepositorioEnMemoria()


@pytest.fixture
def espia():
    return NotificadorEspia()


@pytest.fixture
def reloj():
    return RelojFijo(AHORA)


@pytest.fixture
def reservar(repo, espia, reloj):
    return ReservarCita(repo, espia, reloj)


@pytest.fixture
def cancelar(repo, espia, reloj):
    return CancelarCita(repo, espia, reloj)


# --- ReservarCita ------------------------------------------------------------------------


def test_reserva_asigna_primer_profesional_libre_y_notifica(reservar, espia):
    cita = reservar("Paciente Uno", "600 111 222", "dermatologia", LUNES_10)
    assert (cita.id, cita.profesional.nombre) == (1, "Dr. Pablo Santos")
    assert cita.fin == datetime(2026, 11, 30, 10, 30)
    assert espia.enviados == [
        (
            "600111222",
            "Cita confirmada",
            "ReservaSalud: cita de dermatologia el 30/11/2026 a las 10:00"
            " con Dr. Pablo Santos. Ref. 1",
        )
    ]


def test_segunda_reserva_a_la_misma_hora_va_al_siguiente(reservar):
    reservar("A", "600111222", "dermatologia", LUNES_10)
    assert reservar("B", "600111333", "dermatologia", LUNES_10).profesional.id == 5


def test_sin_profesionales_libres_lanza_sin_disponibilidad_y_no_envia_sms(reservar, espia):
    reservar("A", "600111222", "dermatologia", LUNES_10)
    reservar("B", "600111333", "dermatologia", LUNES_10)
    enviados_antes = list(espia.enviados)

    with pytest.raises(SinDisponibilidad, match="No hay profesionales libres"):
        reservar("C", "600111444", "dermatologia", LUNES_10)

    assert espia.enviados == enviados_antes


def test_especialidad_sin_profesionales_lanza_sin_disponibilidad(reservar, espia):
    # El fake solo tiene cardiología y dermatología: medicina_general es válida pero no hay nadie.
    with pytest.raises(SinDisponibilidad):
        reservar("A", "600111222", "medicina_general", LUNES_10)
    assert espia.enviados == []


def test_reservar_en_el_pasado_depende_del_reloj_inyectado(reservar, reloj):
    reloj.momento = INICIO_LUNES_10 + timedelta(minutes=1)

    with pytest.raises(DatosNoValidos, match="No se puede reservar en el pasado"):
        reservar("A", "600111222", "dermatologia", LUNES_10)


def test_reservar_justo_en_el_instante_actual_se_permite(reservar, reloj):
    # Límite de la regla «inicio < ahora»: inicio == ahora no es pasado.
    reloj.momento = INICIO_LUNES_10

    assert reservar("A", "600111222", "dermatologia", LUNES_10).inicio == INICIO_LUNES_10


def test_cita_cancelada_no_ocupa_el_hueco(reservar, cancelar):
    primera = reservar("A", "600111222", "dermatologia", LUNES_10)
    cancelar(primera.id)

    assert reservar("B", "600111333", "dermatologia", LUNES_10).profesional.id == 4


# --- CancelarCita ------------------------------------------------------------------------


def test_cancelar_cita_inexistente_lanza_cita_no_encontrada(cancelar, espia):
    with pytest.raises(CitaNoEncontrada, match="La cita no existe"):
        cancelar(99)
    assert espia.enviados == []


def test_cancelar_cita_pasada_lanza_operacion_no_permitida(reservar, cancelar, reloj, espia):
    cita = reservar("A", "600111222", "dermatologia", LUNES_10)
    reloj.momento = INICIO_LUNES_10 + timedelta(hours=1)

    with pytest.raises(OperacionNoPermitida, match="La cita ya ha pasado"):
        cancelar(cita.id)
    assert len(espia.enviados) == 1  # solo la confirmación


def test_cancelar_dos_veces_lanza_operacion_no_permitida(reservar, cancelar):
    cita = reservar("A", "600111222", "dermatologia", LUNES_10)
    cancelar(cita.id)

    with pytest.raises(OperacionNoPermitida, match="La cita ya estaba cancelada"):
        cancelar(cita.id)


def test_cancelar_marca_la_cita_y_envia_el_sms(reservar, cancelar, repo, espia):
    cita = reservar("A", "+34 600 111 222", "cardiologia", LUNES_10)

    cancelar(cita.id)

    assert repo.obtener(cita.id).estado == "cancelada"
    assert espia.enviados[-1] == (
        "+34600111222",
        "Cita cancelada",
        "ReservaSalud: se ha cancelado su cita de cardiologia del 30/11/2026 a las 10:00. Ref. 1",
    )


# Regla de las 24 horas con valores límite: la Parte E no pudo probarla de forma determinista.
# comprobar_cancelable usa «inicio - ahora < 24 h»: exactamente 24 h NO es menor: se permite.
@pytest.mark.parametrize(
    ("antelacion", "se_permite"),
    [
        (timedelta(hours=24, minutes=1), True),
        (timedelta(hours=24), True),
        (timedelta(hours=23, minutes=59), False),
    ],
    ids=["24h01m-se-permite", "24h00m-se-permite", "23h59m-se-rechaza"],
)
def test_regla_de_las_24_horas(reservar, cancelar, reloj, espia, antelacion, se_permite):
    cita = reservar("A", "600111222", "dermatologia", LUNES_10)
    reloj.momento = INICIO_LUNES_10 - antelacion

    if se_permite:
        assert cancelar(cita.id).estado == "cancelada"
        assert espia.enviados[-1][1] == "Cita cancelada"
    else:
        with pytest.raises(OperacionNoPermitida, match="24 horas de antelación"):
            cancelar(cita.id)
        assert len(espia.enviados) == 1


# --- ConsultarHistorial ------------------------------------------------------------------


def test_historial_quita_espacios_y_ordena_por_fecha(reservar, repo):
    reservar("A", "600 111 222", "dermatologia", "2026-12-01T09:00:00")
    reservar("A", "600 111 222", "cardiologia", LUNES_10)
    reservar("B", "600 999 888", "cardiologia", LUNES_10)

    citas = ConsultarHistorial(repo)("600 111 222")

    assert [(c.especialidad, c.inicio) for c in citas] == [
        ("cardiologia", INICIO_LUNES_10),
        ("dermatologia", datetime(2026, 12, 1, 9, 0)),
    ]
