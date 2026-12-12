"""
Motor del reporte de horas.

Se encarga de: buscar a la persona en la base de datos, leer los turnos
y pedirle al PDFManager que arme el reporte.
"""
import hashlib
import os
import re
import unicodedata
from typing import Any, Dict, List, Optional

import pandas as pd

from config_coordenadas import CONFIG
from pdf_manager import PDFManager

# Clave del modo masivo. NO viaja en el codigo: se lee del entorno.
#   Windows:  set REPORTE_HORAS_CLAVE_MASIVO=tu_clave
#   Linux:    export REPORTE_HORAS_CLAVE_MASIVO=tu_clave
# Sin esa variable el modo masivo queda deshabilitado.
CLAVE_MASIVO = os.environ.get("REPORTE_HORAS_CLAVE_MASIVO", "").strip()

# Como los turnos llegan en imagen y se anotan a mano, se aceptan las dos formas de escribir M/N
ALIAS_TURNO = {"M/N": "MN", "M-N": "MN"}


class ReporteHorasEngine:
    def __init__(self):
        self.pdf = PDFManager(self._resolver_plantilla())
        self._base: Optional[pd.DataFrame] = None

    @staticmethod
    def _resolver_plantilla() -> str:
        """
        Usa la plantilla institucional si esta en la carpeta; si no, cae en la
        plantilla de ejemplo que viaja con el repo (misma geometria, sin logo).
        """
        institucional = os.path.join(CONFIG["carpeta_template"], CONFIG["archivo_template"])
        if os.path.exists(institucional):
            return institucional
        ejemplo = CONFIG["archivo_template_ejemplo"]
        if os.path.exists(ejemplo):
            return ejemplo
        raise FileNotFoundError(
            "No se encontro ninguna plantilla.\n"
            f"Busque la institucional en: {institucional}\n"
            f"o la de ejemplo en: {os.path.abspath(ejemplo)}"
        )

    # ---------------------------------------------------------------- base de datos

    @property
    def base(self) -> pd.DataFrame:
        """La base de enfermeros, se lee una sola vez."""
        if self._base is None:
            ruta = os.path.join(CONFIG["carpeta_base_datos"], CONFIG["archivo_base_datos"])
            if not os.path.exists(ruta):
                # Sin la base real (no se publica por confidencialidad) se usa la de
                # ejemplo; si tampoco esta, el buscador no encuentra a nadie y el
                # resto de la aplicacion sigue funcionando.
                ejemplo = os.path.join(CONFIG["carpeta_base_datos"],
                                       CONFIG["archivo_base_datos_ejemplo"])
                if not os.path.exists(ejemplo):
                    self._base = pd.DataFrame(
                        columns=["ENFERMEROS", "CEDULA_DE_CIUDADANIA", "Area_De_Servicio"])
                    return self._base
                ruta = ejemplo
            self._base = pd.read_excel(ruta).fillna("")
        return self._base

    @staticmethod
    def _normalizar(texto: Any) -> str:
        """Mayúsculas sin tildes y sin dobles espacios, para comparar nombres."""
        if texto is None:
            return ""
        limpio = unicodedata.normalize("NFD", str(texto))
        limpio = "".join(c for c in limpio if unicodedata.category(c) != "Mn")
        return re.sub(r"\s+", " ", limpio.upper()).strip()

    @staticmethod
    def _texto(valor: Any, defecto: str = "") -> str:
        """Convierte un valor de Excel a texto sin decimales raros (1234567890.0 → 1234567890)."""
        # Excel usa NaN para las celdas vacías, y NaN no es igual a None ni a "".
        if valor is None or valor == "" or (isinstance(valor, float) and pd.isna(valor)):
            return defecto
        if isinstance(valor, float):
            return str(int(valor))
        return str(valor).strip()

    def buscar_persona(self, texto: str) -> Optional[Dict[str, Any]]:
        """
        Busca un enfermero por nombre o por cédula.
        Acepta también nombre parcial: escribir "jorge" encuentra a Jorge Eliecer Laguna.
        Devuelve None si no lo encuentra.
        """
        objetivo = self._normalizar(texto)
        if not objetivo:
            return None
        solo_digitos = re.sub(r"\D", "", objetivo)

        candidatos = []
        for _, fila in self.base.iterrows():
            nombre = self._normalizar(fila.get("ENFERMEROS"))
            cedula = self._texto(fila.get("CEDULA_DE_CIUDADANIA"))
            datos = {
                "nombre": self._texto(fila.get("ENFERMEROS")),
                "cedula": cedula,
                "servicio": self._texto(fila.get("Area_De_Servicio"), CONFIG["servicio_default"]),
                "encontrado": True,
            }
            if objetivo == nombre or (solo_digitos and solo_digitos == re.sub(r"\D", "", cedula)):
                return datos
            if solo_digitos and solo_digitos in re.sub(r"\D", "", cedula):
                candidatos.append((2, datos))          # la cédula contiene lo escrito
            elif nombre.startswith(objetivo):
                candidatos.append((3, datos))          # el nombre arranca como escribiste
            elif objetivo in nombre:
                candidatos.append((4, datos))          # el nombre contiene lo escrito

        return min(candidatos, key=lambda c: c[0])[1] if candidatos else None

    def firma(self) -> Optional[str]:
        """Ruta de tu firma, si el archivo existe."""
        ruta = CONFIG["firma"]
        return ruta if os.path.exists(ruta) else None

    # ---------------------------------------------------------------- turnos

    @staticmethod
    def limpiar_turnos(turnos: Dict[Any, Any]) -> Dict[int, str]:
        """Deja solo los turnos válidos (D, N, M, T, MN) y los pasa a mayúscula."""
        disponibles = CONFIG["turnos_disponibles"]
        limpios: Dict[int, str] = {}
        for dia, codigo in turnos.items():
            if dia in (None, "") or codigo in (None, ""):
                continue
            valor = str(codigo).strip().upper()
            valor = ALIAS_TURNO.get(valor, valor)
            if valor in disponibles:
                try:
                    limpios[int(dia)] = valor
                except (TypeError, ValueError):
                    continue
        return limpios

    def total_horas(self, turnos: Dict[int, str]) -> int:
        disponibles = CONFIG["turnos_disponibles"]
        return sum(disponibles[t]["horas"] for t in turnos.values())

    @staticmethod
    def _nombre_archivo(nombre: str) -> str:
        limpio = re.sub(r'[<>:"/\\|?*]', "_", str(nombre))
        return re.sub(r"\s+", "_", limpio.strip())

    @staticmethod
    def _nombre_mes(mes: str) -> str:
        """El mes sin el año, en mayúsculas: 'AGOSTO 2026' -> 'AGOSTO'."""
        palabras = [p for p in re.split(r"\s+", str(mes).strip())
                    if p and not re.search(r"\d", p)]
        # la palabra "de" no es parte del mes: 'DICIEMBRE DE 2026' -> 'DICIEMBRE'
        palabras = [p for p in palabras if p.upper() != "DE"]
        limpio = re.sub(r'[<>:"/\\|?*]', "_", "_".join(palabras).upper())
        return limpio or "MES"

    @staticmethod
    def _ruta_libre(carpeta: str, nombre: str) -> str:
        """Si el PDF ya existe, le agrega (2), (3)... para no pisar el anterior."""
        base = ReporteHorasEngine._nombre_archivo(nombre)
        ruta = os.path.join(carpeta, f"{base}.pdf")
        n = 2
        while os.path.exists(ruta):
            ruta = os.path.join(carpeta, f"{base} ({n}).pdf")
            n += 1
        return ruta

    # ---------------------------------------------------------------- excel

    def leer_excel(self, ruta: str) -> List[Dict[str, Any]]:
        """Lee el cuadro de turnos del mes y devuelve una entrada por enfermero."""
        if not os.path.exists(ruta):
            raise FileNotFoundError("No se encontró el archivo.")

        df = pd.read_excel(ruta)

        columna = next(
            (c for c in df.columns if self._normalizar(c).startswith("ENFERMEROS")), None
        )
        if columna is None:
            raise ValueError(
                "El archivo no tiene la columna 'ENFERMEROS'. "
                "Revisá que la primera columna se llame así."
            )
        df = df.rename(columns={columna: "ENFERMEROS"})

        # Si el cuadro trae la cédula ("C.C. No." y nombres parecidos), se respeta:
        # manda lo que dice el archivo sobre lo que diga la base de datos.
        col_cedula = next(
            (c for c in df.columns
             if self._normalizar(c).replace(".", "").replace(" ", "")
             in {"CCNO", "CC", "CEDULA", "CEDULADECIUDADANIA", "NROCEDULA"}),
            None,
        )

        personas = []
        for _, fila in df.iterrows():
            nombre = self._texto(fila.get("ENFERMEROS"))
            if not nombre:
                continue
            crudos = {d: fila[d] for d in range(1, 32)
                      if d in fila.index and pd.notna(fila[d])}
            persona = {
                "nombre": nombre,
                "turnos": self.limpiar_turnos(crudos),
                "cedula": self._texto(fila.get(col_cedula)) if col_cedula else "",
            }
            if not persona["cedula"]:
                encontrada = self.buscar_persona(nombre)
                if encontrada:
                    persona["cedula"] = encontrada["cedula"]
                    persona["servicio"] = encontrada["servicio"]
                else:
                    persona["servicio"] = CONFIG["servicio_default"]
            else:
                encontrada = self.buscar_persona(nombre) or {}
                persona["servicio"] = encontrada.get("servicio", CONFIG["servicio_default"])
            personas.append(persona)

        if not personas:
            raise ValueError("El archivo no tiene ningún nombre en la columna ENFERMEROS.")
        return personas

    # ---------------------------------------------------------------- generación

    def generar(self, datos: Dict[str, Any]) -> Dict[str, Any]:
        """Genera el PDF de una persona. Devuelve la ruta y el total de horas."""
        nombre = self._texto(datos.get("nombre"))
        if not nombre:
            raise ValueError("Falta el nombre.")

        mes = self._texto(datos.get("mes"))
        if not mes:
            raise ValueError("Falta el mes.")

        turnos = self.limpiar_turnos(datos.get("turnos") or {})
        if not turnos:
            raise ValueError("No marcaste ningún turno.")

        persona = self.buscar_persona(nombre) or {}
        cedula = (self._texto(datos.get("cedula"))
                  or self._texto(persona.get("cedula"))
                  or "000000000")
        servicio = (self._texto(datos.get("servicio"))
                    or persona.get("servicio")
                    or CONFIG["servicio_default"])

        carpeta = CONFIG["carpeta_reportes"]
        os.makedirs(carpeta, exist_ok=True)
        # El archivo se llama NOMBRE_MES: "PERSONA DEMO UNO" + "NOVIEMBRE 2026"
        # -> "PERSONA_DEMO_UNO_NOVIEMBRE.pdf"
        ruta_destino = self._ruta_libre(carpeta, f"{nombre} {self._nombre_mes(mes)}")

        # Días con VoBo. Solo cuentan si de verdad tienen turno.
        try:
            extras = {int(d) for d in (datos.get("extras") or [])} & set(turnos)
        except (TypeError, ValueError):
            extras = set()

        ruta_pdf = self.pdf.generar(
            {
                "nombre": nombre,
                "cedula": cedula,
                "servicio": servicio,
                "mes": mes,
                "turnos": turnos,
                "extras": extras,
            },
            os.path.splitext(os.path.basename(ruta_destino))[0],
        )
        return {"ruta": ruta_pdf, "total_horas": self.total_horas(turnos), "turnos": len(turnos)}

    def verificar_clave(self, clave: str) -> bool:
        return hashlib.sha256(clave.encode()).hexdigest() == CLAVE_MASIVO

    def generar_todos(self, personas: List[Dict[str, Any]], mes: str) -> List[Dict[str, str]]:
        """Genera el PDF de varias personas. Los que fallan no cortan a los demás."""
        resultados = []
        for persona in personas:
            try:
                info = self.generar({**persona, "mes": mes})
                resultados.append({"nombre": persona["nombre"], "estado": "ok",
                                   "ruta": info["ruta"]})
            except Exception as exc:
                resultados.append({"nombre": persona["nombre"], "estado": "error",
                                   "mensaje": str(exc)})
        return resultados
