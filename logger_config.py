"""Guarda un log de lo que va pasando, para saber qué falló si algo sale mal."""
import logging
import os
from datetime import datetime

CARPETA_LOGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")


def setup_logger(nombre: str = "reporte_horas") -> logging.Logger:
    log = logging.getLogger(nombre)
    if log.handlers:
        return log

    os.makedirs(CARPETA_LOGS, exist_ok=True)
    archivo = os.path.join(CARPETA_LOGS, f"reporte_horas_{datetime.now():%Y%m%d}.log")

    formato = logging.Formatter("%(asctime)s  %(levelname)-7s  %(message)s", "%H:%M:%S")

    a_archivo = logging.FileHandler(archivo, encoding="utf-8")
    a_archivo.setLevel(logging.DEBUG)
    a_archivo.setFormatter(formato)

    a_pantalla = logging.StreamHandler()
    a_pantalla.setLevel(logging.WARNING)
    a_pantalla.setFormatter(formato)

    log.setLevel(logging.INFO)
    log.addHandler(a_archivo)
    log.addHandler(a_pantalla)
    return log
