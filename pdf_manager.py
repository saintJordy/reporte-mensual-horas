"""Genera los PDFs de horas: dibuja los datos encima del formato oficial."""
import io
import os
from typing import Any, Dict, Optional

from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from config_coordenadas import CONFIG
from logger_config import setup_logger

logger = setup_logger(__name__)


class PDFManager:
    """Rellena el formato oficial con los datos de un enfermero."""

    def __init__(self, ruta_template: str):
        if not os.path.exists(ruta_template):
            raise FileNotFoundError(f"No se encontró el formato oficial: {ruta_template}")
        self.ruta_template = ruta_template
        logger.info("Generador de PDF listo")

    def _firma_texto(self, can: canvas.Canvas, nombre: str) -> None:
        """Escribe el nombre de quien reporta sobre la línea de firma del formato."""
        x, y = CONFIG["posiciones_firma"]
        can.setFont("Helvetica", 12)
        can.drawString(x, y, nombre)
        logger.info(f"Nombre de quien reporta escrito en la línea de firma: {nombre}")

    def _encabezado(self, can: canvas.Canvas, datos: Dict[str, Any]) -> None:
        pos = CONFIG["encabezado"]
        can.setFont("Helvetica", 12)
        can.drawString(*pos["mes_reportado"], datos["mes"])
        can.drawString(*pos["nombre"], datos["nombre"])
        can.drawString(*pos["cedula"], datos["cedula"])

    def _tabla_turnos(self, can: canvas.Canvas, datos: Dict[str, Any]) -> int:
        """Dibuja una fila por día y devuelve el total de horas."""
        tabla = CONFIG["turnos"]
        disponibles = CONFIG["turnos_disponibles"]
        extras = datos.get("extras") or set()
        y = tabla["y_inicio"]
        total = 0

        for dia in range(1, 32):
            info = disponibles.get(datos["turnos"].get(dia))
            if info:
                can.drawString(tabla["x_jornada"], y, info["nombre"])
                can.drawString(tabla["x_servicio"], y, datos["servicio"])
                can.drawString(tabla["x_horas"], y, str(info["horas"]))
                if dia in extras:          # VoBo. de los turnos extra
                    can.drawString(tabla["x_vobo"], y, info["nombre"])
                total += info["horas"]
            y -= tabla["y_decremento"]

        return total

    def generar(self, datos: Dict[str, Any], nombre_archivo: str) -> str:
        """
        Crea el PDF de un enfermero.

        datos = {nombre, cedula, servicio, mes, turnos}
        turnos = {1: "D", 2: "N", ...}  (números de día como claves)
        """
        faltantes = [k for k in ("nombre", "cedula", "servicio", "mes", "turnos") if k not in datos]
        if faltantes:
            raise ValueError(f"Faltan datos para generar el reporte: {', '.join(faltantes)}")

        try:
            buffer = io.BytesIO()
            can = canvas.Canvas(buffer, pagesize=letter)

            self._encabezado(can, datos)
            total = self._tabla_turnos(can, datos)

            can.setFont("Helvetica", 12)
            can.drawString(*CONFIG["totales"]["total_horas_tabla"], str(total))
            can.drawString(*CONFIG["totales"]["total_horas_resumen"], str(total))

            self._firma_texto(can, datos["nombre"])
            can.save()

            # Se dibuja encima del formato oficial.
            # El archivo debe quedar abierto mientras pypdf lee sus páginas (hace eso
            # de forma perezosa, no carga todo en memoria de una vez).
            buffer.seek(0)
            dibujado = PdfReader(buffer)

            with open(self.ruta_template, "rb") as archivo:
                formato = PdfReader(archivo)
                salida = PdfWriter()
                pagina = formato.pages[0]
                pagina.merge_page(dibujado.pages[0])
                salida.add_page(pagina)

                carpeta = CONFIG["carpeta_reportes"]
                os.makedirs(carpeta, exist_ok=True)
                ruta = os.path.join(carpeta, f"{nombre_archivo}.pdf")
                with open(ruta, "wb") as salida_pdf:
                    salida.write(salida_pdf)

            logger.info(f"Reporte listo: {ruta} ({total} horas)")
            return ruta

        except Exception as exc:
            logger.error(f"No se pudo generar el reporte: {exc}")
            raise
