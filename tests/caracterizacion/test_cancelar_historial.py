"""Caracterización de DELETE /citas/{id}, del historial y de las rutas de consulta (Paso E.4).

La regla de las 24 horas NO se caracteriza aquí: para probarla, la cita tendría que empezar
dentro de las próximas 24 horas, y eso depende del día y la hora a la que se ejecute la prueba
(mañana puede ser sábado, o pueden ser ya las 20:00). Sería una prueba no determinista.
Se prueba en la Parte G, con un reloj fijo (tests/unit).
"""

from tests.caracterizacion.conftest import dia_laborable, solicitud


def _reservar(cliente, **cambios) -> dict:
    r = cliente.post("/citas", json=solicitud(**cambios))
    assert r.status_code == 201
    return r.json()


def test_cancelar_con_antelacion_devuelve_204_y_envia_sms(cliente, buzon_sms):
    inicio = dia_laborable(hora=9, minuto=30)
    cita = _reservar(cliente, inicio=inicio.isoformat())

    r = cliente.delete(f"/citas/{cita['id']}")

    assert r.status_code == 204
    assert r.content == b""
    sms = buzon_sms.mensajes()
    assert len(sms) == 2  # confirmación + cancelación
    assert sms[1] == {
        "para": "34600111222@sms.reservasalud.test",
        "asunto": "Cita cancelada",
        "texto": (
            f"ReservaSalud: se ha cancelado su cita de dermatologia del {inicio:%d/%m/%Y}"
            " a las 09:30. Ref. 1"
        ),
    }


def test_cancelar_dos_veces_devuelve_409(cliente, buzon_sms):
    cita = _reservar(cliente)
    cliente.delete(f"/citas/{cita['id']}")

    r = cliente.delete(f"/citas/{cita['id']}")

    assert r.status_code == 409
    assert r.json() == {"detail": "La cita ya estaba cancelada"}
    assert len(buzon_sms.mensajes()) == 2  # el segundo intento no envía otro SMS


def test_cancelar_cita_inexistente_devuelve_404(cliente, buzon_sms):
    r = cliente.delete("/citas/999")

    assert r.status_code == 404
    assert r.json() == {"detail": "La cita no existe"}
    assert buzon_sms.mensajes() == []


def test_id_no_numerico_lo_rechaza_fastapi_con_422(cliente):
    r = cliente.delete("/citas/abc")

    assert r.status_code == 422


def test_cita_cancelada_libera_el_hueco(cliente):
    inicio = dia_laborable(hora=10).isoformat()
    primera = _reservar(cliente, paciente="Paciente A", inicio=inicio)
    cliente.delete(f"/citas/{primera['id']}")

    nueva = _reservar(cliente, paciente="Paciente B", inicio=inicio)

    assert primera["profesional"] == nueva["profesional"] == "Dr. Pablo Santos"
    assert nueva["id"] == 2


def test_historial_ordenado_por_fecha_y_con_estado(cliente):
    tarde = dia_laborable(dias_vista=14, hora=16)
    pronto = dia_laborable(dias_vista=7, hora=9)
    c1 = _reservar(cliente, inicio=tarde.isoformat())
    c2 = _reservar(cliente, especialidad="cardiologia", inicio=pronto.isoformat())
    _reservar(cliente, telefono="+34600999888", inicio=pronto.isoformat())  # otro paciente
    cliente.delete(f"/citas/{c1['id']}")

    r = cliente.get("/pacientes/+34600111222/citas")

    assert r.status_code == 200
    assert r.json() == [
        {
            "id": c2["id"],
            "profesional": "Dra. Lucía Ferrer",
            "especialidad": "cardiologia",
            "inicio": pronto.isoformat(),
            "fin": pronto.replace(minute=45).isoformat(),
            "estado": "activa",
        },
        {
            "id": c1["id"],
            "profesional": "Dr. Pablo Santos",
            "especialidad": "dermatologia",
            "inicio": tarde.isoformat(),
            "fin": tarde.replace(minute=30).isoformat(),
            "estado": "cancelada",
        },
    ]


def test_historial_quita_los_espacios_del_telefono(cliente):
    _reservar(cliente, telefono="600 111 333")

    r = cliente.get("/pacientes/600 111 333/citas")

    assert r.status_code == 200
    assert [c["id"] for c in r.json()] == [1]


def test_historial_no_normaliza_el_prefijo(cliente):
    # Comportamiento actual: se guarda el teléfono tal cual (sin espacios), así que
    # «+34600111222» y «600111222» son pacientes distintos para el historial.
    _reservar(cliente, telefono="+34600111222")

    r = cliente.get("/pacientes/600111222/citas")

    assert r.json() == []


def test_paciente_sin_citas_recibe_lista_vacia(cliente):
    r = cliente.get("/pacientes/600000000/citas")

    assert r.status_code == 200
    assert r.json() == []


def test_especialidades_con_su_duracion(cliente):
    r = cliente.get("/especialidades")

    assert r.status_code == 200
    assert r.json() == [
        {"especialidad": "cardiologia", "duracion_min": 45},
        {"especialidad": "dermatologia", "duracion_min": 30},
        {"especialidad": "medicina_general", "duracion_min": 30},
    ]


def test_salud(cliente):
    assert cliente.get("/salud").json() == {"estado": "ok"}
