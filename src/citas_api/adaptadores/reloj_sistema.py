"""Adaptador del reloj: la hora real del sistema. En las pruebas se sustituye por un RelojFijo."""

from datetime import datetime


class RelojSistema:
    def ahora(self) -> datetime:
        return datetime.now()
