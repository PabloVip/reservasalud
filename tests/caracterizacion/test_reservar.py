"""Caracterización de POST /citas (Paso E.2): fija lo que la reserva HACE hoy, incluidos los SMS."""

from datetime import timedelta

import pytest

from tests.caracterizacion.conftest import dia_laborable, solicitud


def test_cardiologia_dura_45_minutos(cliente):
    inicio = dia_laborable(hora=9)

    r = cliente.post(
        "/citas", json=solicitud(especialidad="cardiologia", inicio=inicio.isoformat())
    )

    assert r.status_code == 201
    assert r.json()["fin"] == inicio.replace(minute=45).isoformat()
    assert r.json()["profesional"] == "Dra. Lucía Ferrer"


def test_otras_especialidades_duran_30_minutos(cliente):
    inicio = dia_laborable(hora=11)

    r = cliente.post(
        "/citas", json=solicitud(especialidad="medicina_general", inicio=inicio.isoformat())
    )

    assert r.status_code == 201
    assert r.json() == {
        "id": 1,
        "profesional": "Dr. Javier Ortega",
        "especialidad": "medicina_general",
        "inicio": inicio.isoformat(),
        "fin": (inicio + timedelta(minutes=30)).isoformat(),
    }


def test_hora_ocupada_asigna_el_siguiente_profesional_en_orden(cliente):
    inicio = dia_laborable(hora=10).isoformat()

    r1 = cliente.post("/citas", json=solicitud(paciente="Paciente A", inicio=inicio))
    r2 = cliente.post("/citas", json=solicitud(paciente="Paciente B", inicio=inicio))

    assert (r1.status_code, r2.status_code) == (201, 201)
    assert [r1.json()["profesional"], r2.json()["profesional"]] == [
        "Dr. Pablo Santos",
        "Dra. Elena Vidal",
    ]
    assert [r1.json()["id"], r2.json()["id"]] == [1, 2]


def test_todos_ocupados_devuelve_409_sin_enviar_sms(cliente, buzon_sms):
    inicio = dia_laborable(hora=10).isoformat()
    cliente.post("/citas", json=solicitud(paciente="Paciente A", inicio=inicio))
    cliente.post("/citas", json=solicitud(paciente="Paciente B", inicio=inicio))

    r = cliente.post("/citas", json=solicitud(paciente="Paciente C", inicio=inicio))

    assert r.status_code == 409
    assert r.json() == {"detail": "No hay profesionales libres"}
    assert len(buzon_sms.mensajes()) == 2  # solo las dos reservas que sí entraron


def test_telefono_con_espacios_se_normaliza(cliente, buzon_sms):
    r = cliente.post("/citas", json=solicitud(telefono="+34 600 111 222"))

    assert r.status_code == 201
    assert buzon_sms.mensajes()[0]["para"] == "34600111222@sms.reservasalud.test"


def test_texto_exacto_del_sms_de_confirmacion(cliente, buzon_sms):
    inicio = dia_laborable(hora=12, minuto=15)

    cliente.post("/citas", json=solicitud(especialidad="cardiologia", inicio=inicio.isoformat()))

    assert buzon_sms.mensajes() == [
        {
            "para": "34600111222@sms.reservasalud.test",
            "asunto": "Cita confirmada",
            "texto": (
                f"ReservaSalud: cita de cardiologia el {inicio:%d/%m/%Y} a las 12:15"
                " con Dra. Lucía Ferrer. Ref. 1"
            ),
        }
    ]


@pytest.mark.parametrize(
    ("cambios", "detalle"),
    [
        ({"especialidad": "traumatologia"}, "Especialidad desconocida"),
        ({"paciente": ""}, "Faltan datos del paciente"),
        ({"telefono": "600 111 22"}, "Teléfono no válido"),
        ({"telefono": "600-111-222"}, "Teléfono no válido"),
        ({"inicio": "el lunes a las diez"}, "Fecha no válida"),
        ({"inicio": "2020-01-06T10:00:00"}, "No se puede reservar en el pasado"),
    ],
    ids=[
        "especialidad-desconocida",
        "paciente-vacio",
        "telefono-corto",
        "telefono-con-guiones",
        "fecha-ilegible",
        "fecha-pasada",
    ],
)
def test_datos_no_validos_devuelven_422_sin_sms(cliente, buzon_sms, cambios, detalle):
    r = cliente.post("/citas", json=solicitud(**cambios))

    assert r.status_code == 422
    assert r.json() == {"detail": detalle}
    assert buzon_sms.mensajes() == []


def test_con_dos_errores_gana_la_primera_validacion(cliente):
    # El orden de las validaciones es observable: con dos errores, el mensaje es el del primero.
    r = cliente.post("/citas", json=solicitud(especialidad="podologia", telefono="123"))

    assert r.status_code == 422
    assert r.json() == {"detail": "Especialidad desconocida"}


def test_cardiologia_10_00_y_10_15_van_a_la_misma_profesional_aunque_se_solapan(cliente):
    # COMPORTAMIENTO SOSPECHOSO, fijado a propósito (Issue #6).
    # La cita de las 10:00 dura 45 min (hasta las 10:45), pero el heredado solo considera
    # ocupado a un profesional si otra cita EMPIEZA a la misma hora exacta. Por eso la de las
    # 10:15 se asigna también a la Dra. Lucía Ferrer, que estará atendiendo a otro paciente.
    # No se corrige en el Lab 2: una prueba de caracterización fija lo que el sistema hace hoy.
    diez = dia_laborable(hora=10)
    diez_y_cuarto = diez.replace(minute=15)

    r1 = cliente.post("/citas", json=solicitud(especialidad="cardiologia", inicio=diez.isoformat()))
    r2 = cliente.post(
        "/citas", json=solicitud(especialidad="cardiologia", inicio=diez_y_cuarto.isoformat())
    )

    assert (r1.status_code, r2.status_code) == (201, 201)
    assert r1.json()["profesional"] == "Dra. Lucía Ferrer"
    assert r2.json()["profesional"] == "Dra. Lucía Ferrer"
