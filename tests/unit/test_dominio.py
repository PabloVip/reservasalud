"""Pruebas unitarias de las reglas puras del dominio (sin dobles: no hay dependencias)."""

from datetime import datetime

import pytest

from citas_api.dominio.agenda import Franja, solapa
from citas_api.dominio.errores import DatosNoValidos
from citas_api.dominio.modelos import normalizar_telefono, validar_solicitud

AHORA = datetime(2026, 11, 23, 9, 0)


@pytest.mark.parametrize(
    ("telefono", "esperado"),
    [("600 111 222", "600111222"), ("+34 600 111 222", "+34600111222"), ("600111222", "600111222")],
)
def test_normalizar_telefono_quita_espacios(telefono, esperado):
    assert normalizar_telefono(telefono) == esperado


@pytest.mark.parametrize("telefono", ["60011122", "600-111-222", "+34 abc 111 222", "+"])
def test_normalizar_telefono_rechaza_formatos_no_validos(telefono):
    with pytest.raises(DatosNoValidos, match="Teléfono no válido"):
        normalizar_telefono(telefono)


def test_validar_solicitud_devuelve_intervalo_segun_especialidad():
    tel, ini, fin = validar_solicitud("A", "600 111 222", "cardiologia", "2026-11-30T19:30", AHORA)
    assert (tel, ini, fin) == (
        "600111222",
        datetime(2026, 11, 30, 19, 30),
        datetime(2026, 11, 30, 20, 15),
    )


def test_solapa_solo_compara_el_inicio_como_el_heredado():
    # Fija el comportamiento heredado (Issue #6): dos franjas que se pisan pero no empiezan igual
    # NO se consideran solapadas.
    diez = Franja(1, datetime(2026, 11, 30, 10, 0), datetime(2026, 11, 30, 10, 45))
    diez_y_cuarto = Franja(1, datetime(2026, 11, 30, 10, 15), datetime(2026, 11, 30, 11, 0))
    assert solapa(diez, diez) is True
    assert solapa(diez, diez_y_cuarto) is False
