"""Caracterización del horario (Paso E.3): partición de equivalencia y valores límite.

Regla del heredado (servicio_citas.py, reservar):
    inicio.weekday() >= 5                              -> «La consulta no abre en fin de semana»
    inicio.minute % 15 != 0 or inicio.second != 0      -> «Las citas empiezan cada 15 minutos»
    inicio.time() < 08:00 or inicio.time() > 19:30     -> «Fuera del horario de consulta»
Usa < y >, así que los dos límites (08:00 y 19:30) son VÁLIDOS.
"""

from datetime import timedelta

import pytest

from tests.caracterizacion.conftest import dia_laborable, solicitud

FUERA = "Fuera del horario de consulta"
CADA_15 = "Las citas empiezan cada 15 minutos"

# Partición de equivalencia: un representante de cada clase.
# Valores límite: justo debajo, en el límite y justo encima de 08:00 y de 19:30 (paso de 15 min).
CASOS = [
    # (hora, minuto, detalle esperado o None si se acepta)
    pytest.param(6, 0, FUERA, id="EP-antes-apertura-06:00"),
    pytest.param(10, 30, None, id="EP-dentro-10:30"),
    pytest.param(21, 0, FUERA, id="EP-despues-ultimo-inicio-21:00"),
    pytest.param(10, 10, CADA_15, id="EP-minuto-no-multiplo-10:10"),
    pytest.param(7, 45, FUERA, id="BVA-07:45"),
    pytest.param(8, 0, None, id="BVA-08:00"),
    pytest.param(8, 15, None, id="BVA-08:15"),
    pytest.param(19, 15, None, id="BVA-19:15"),
    pytest.param(19, 30, None, id="BVA-19:30"),
    pytest.param(19, 45, FUERA, id="BVA-19:45"),
]


@pytest.mark.parametrize(("hora", "minuto", "detalle"), CASOS)
def test_horario_de_inicio(cliente, hora, minuto, detalle):
    inicio = dia_laborable(hora=hora, minuto=minuto)

    r = cliente.post("/citas", json=solicitud(inicio=inicio.isoformat()))

    if detalle is None:
        assert r.status_code == 201
        assert r.json()["inicio"] == inicio.isoformat()
    else:
        assert r.status_code == 422
        assert r.json() == {"detail": detalle}


@pytest.mark.parametrize("dias_hasta_finde", [5, 6], ids=["sabado", "domingo"])
def test_fin_de_semana_se_rechaza(cliente, dias_hasta_finde):
    d = dia_laborable(dias_vista=14)
    finde = d + timedelta(days=dias_hasta_finde - d.weekday())

    r = cliente.post("/citas", json=solicitud(inicio=finde.isoformat()))

    assert finde.weekday() == dias_hasta_finde
    assert r.status_code == 422
    assert r.json() == {"detail": "La consulta no abre en fin de semana"}


def test_segundos_distintos_de_cero_se_rechazan(cliente):
    inicio = dia_laborable(hora=10).replace(second=30)

    r = cliente.post("/citas", json=solicitud(inicio=inicio.isoformat()))

    assert r.status_code == 422
    assert r.json() == {"detail": CADA_15}


def test_cardiologia_a_las_19_30_termina_a_las_20_15_y_se_acepta(cliente):
    # Pregunta incómoda: el último inicio es 19:30, pero la cita de cardiología dura 45 min.
    # La API la acepta y termina a las 20:15, después del cierre. Se fija tal cual (Issue #7).
    inicio = dia_laborable(hora=19, minuto=30)

    r = cliente.post(
        "/citas", json=solicitud(especialidad="cardiologia", inicio=inicio.isoformat())
    )

    assert r.status_code == 201
    assert r.json()["fin"] == inicio.replace(hour=20, minute=15).isoformat()
