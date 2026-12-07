"""La capa HTTP con dobles: se monta la aplicación real con crear_app, sin Docker."""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from citas_api.api.app import Dependencias, crear_app
from tests.unit.dobles import NotificadorEspia, RelojFijo, RepositorioEnMemoria

AHORA = datetime(2026, 11, 23, 9, 0)  # lunes
SOLICITUD = {
    "paciente": "Paciente Prueba Uno",
    "telefono": "+34 600 111 222",
    "especialidad": "dermatologia",
    "inicio": "2026-11-30T10:00:00",
}


@pytest.fixture
def espia():
    return NotificadorEspia()


@pytest.fixture
def cliente(espia):
    app = crear_app(Dependencias(RepositorioEnMemoria(), espia, RelojFijo(AHORA)))
    with TestClient(app) as c:
        yield c


def test_reservar_devuelve_201_con_la_cita(cliente, espia):
    r = cliente.post("/citas", json=SOLICITUD)

    assert r.status_code == 201
    assert r.json() == {
        "id": 1,
        "profesional": "Dr. Pablo Santos",
        "especialidad": "dermatologia",
        "inicio": "2026-11-30T10:00:00",
        "fin": "2026-11-30T10:30:00",
    }
    assert len(espia.enviados) == 1


def test_datos_no_validos_se_traducen_a_422(cliente):
    r = cliente.post("/citas", json={**SOLICITUD, "especialidad": "traumatologia"})

    assert r.status_code == 422
    assert r.json() == {"detail": "Especialidad desconocida"}


def test_sin_disponibilidad_se_traduce_a_409(cliente):
    cliente.post("/citas", json=SOLICITUD)
    cliente.post("/citas", json=SOLICITUD)

    r = cliente.post("/citas", json=SOLICITUD)

    assert r.status_code == 409
    assert r.json() == {"detail": "No hay profesionales libres"}


def test_cita_no_encontrada_se_traduce_a_404(cliente):
    r = cliente.delete("/citas/99")

    assert r.status_code == 404
    assert r.json() == {"detail": "La cita no existe"}


def test_operacion_no_permitida_se_traduce_a_409(cliente):
    cliente.post("/citas", json=SOLICITUD)
    assert cliente.delete("/citas/1").status_code == 204

    r = cliente.delete("/citas/1")

    assert r.status_code == 409
    assert r.json() == {"detail": "La cita ya estaba cancelada"}


def test_historial_incluye_el_estado(cliente):
    cliente.post("/citas", json=SOLICITUD)

    r = cliente.get("/pacientes/+34600111222/citas")

    assert r.status_code == 200
    assert r.json()[0]["estado"] == "activa"


def test_especialidades_y_salud(cliente):
    assert len(cliente.get("/especialidades").json()) == 3
    assert cliente.get("/salud").json() == {"estado": "ok"}
