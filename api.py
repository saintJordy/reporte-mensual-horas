"""Servidor web del reporte de horas. Solo corre en esta computadora (127.0.0.1)."""
import os
import shutil
import threading
import time
from typing import Any, Dict, List

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config_coordenadas import CONFIG
from engine import ReporteHorasEngine

app = FastAPI(title="Reporte de horas", docs_url=None, redoc_url=None)

for carpeta in ("carpeta_reportes", "carpeta_temporales", "carpeta_firmas"):
    os.makedirs(CONFIG[carpeta], exist_ok=True)
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

engine = ReporteHorasEngine()


@app.get("/")
def pagina():
    return FileResponse("static/index.html")


class BuscarRequest(BaseModel):
    texto: str


@app.post("/api/buscar")
def buscar(req: BuscarRequest):
    """Busca un enfermero por nombre o por cédula."""
    try:
        persona = engine.buscar_persona(req.texto)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    if not persona:
        return {"encontrado": False}
    return {"encontrado": True, **persona, "firma": engine.firma() is not None}


@app.post("/api/excel")
async def subir_excel(archivo: UploadFile = File(...)):
    """Sube el cuadro de turnos del mes y devuelve los turnos de cada quien."""
    if not archivo.filename or not archivo.filename.lower().endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Solo se admiten archivos Excel (.xlsx o .xls).")

    destino = os.path.join(CONFIG["carpeta_temporales"],
                           os.path.basename(archivo.filename))
    try:
        with open(destino, "wb") as salida:
            await archivo.seek(0)
            shutil.copyfileobj(archivo.file, salida)
        personas = engine.leer_excel(destino)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        os.remove(destino)

    for persona in personas:
        encontrada = engine.buscar_persona(persona["nombre"])
        persona["encontrada"] = bool(encontrada)
        if encontrada:
            persona["cedula"] = encontrada["cedula"]
            persona["servicio"] = encontrada["servicio"]
    return {"personas": personas}


class GenerarRequest(BaseModel):
    # Sin valores por defecto: si faltara alguno, la validación de engine.py
    # responde con un mensaje en claro en vez de un error técnico de pydantic.
    nombre: str = ""
    cedula: str = ""
    servicio: str = ""
    mes: str = ""
    turnos: Dict[Any, Any] = {}
    extras: List[Any] = []


@app.post("/api/generar")
def generar(req: GenerarRequest):
    """Genera el PDF de una persona."""
    try:
        return {"ok": True, **engine.generar(req.model_dump())}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


class MasivoRequest(BaseModel):
    mes: str
    clave: str
    turnos: Dict[str, List[Dict[str, Any]]] = {}


@app.post("/api/generar-todos")
def generar_todos(req: MasivoRequest):
    """Genera varios PDFs de una vez. Necesita la clave."""
    if not engine.verificar_clave(req.clave):
        raise HTTPException(
            status_code=401,
            detail="Clave incorrecta, o el modo masivo esta deshabilitado "
                    "(falta la variable de entorno REPORTE_HORAS_CLAVE_MASIVO).")

    personas = [p for lista in req.turnos.values() for p in lista if p.get("turnos")]
    if not personas:
        raise HTTPException(status_code=400, detail="No hay turnos para generar.")

    resultados = engine.generar_todos(personas, req.mes)
    return {
        "ok": True,
        "total": len(resultados),
        "generados": sum(1 for r in resultados if r["estado"] == "ok"),
        "resultados": resultados,
    }


@app.post("/api/salir")
def salir():
    """Cierra el servidor. La terminal se cierra sola."""
    def apagar():
        time.sleep(0.5)
        os._exit(0)

    threading.Thread(target=apagar, daemon=True).start()
    return {"ok": True}
