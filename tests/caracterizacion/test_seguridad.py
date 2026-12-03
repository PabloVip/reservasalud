"""Prueba de regresión de seguridad (Paso E.5).

A diferencia del resto de la carpeta, esta prueba NO fija el comportamiento heredado: fija el
correcto. Reproduce el ataque del Paso C.5 contra el historial de pacientes (CWE-89): un
«teléfono» con comillas no puede devolver las citas de otro paciente.
"""

from tests.caracterizacion.conftest import solicitud


def test_historial_no_es_vulnerable_a_inyeccion_sql(cliente):
    cliente.post("/citas", json=solicitud(telefono="+34600111222"))

    r = cliente.get("/pacientes/x' OR '1'='1/citas")

    assert r.status_code == 200
    assert r.json() == []
