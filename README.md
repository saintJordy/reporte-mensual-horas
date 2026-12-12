# Reporte Mensual de Horas

Aplicacion web que reemplaza el diligenciamiento manual del reporte mensual de horas
de un servicio de enfermeria: el usuario marca los turnos en pantalla y el sistema arma
el PDF en el formato institucional, con los turnos leidos desde Excel cuando el cuadro
ya viene en ese formato.

El problema real: en el hospital el reporte se armaba turno por turno a mano, con
errores de transcripcion y horas perdidas. Esta herramienta lo deja en minutos.

## Que hace

- Marca turnos y horas extra en una interfaz web y genera el PDF del formato oficial.
- Lee los turnos directamente del Excel cuando el cuadro ya viene en ese formato.
- Modo masivo protegido por clave para procesar el mes completo de una vez.
- Bitacora de ejecucion (log) de cada operacion.
- Validacion de datos antes de escribir (Pydantic) y control de versiones con Git.

## Stack

- Python 3.12
- FastAPI + Uvicorn
- pandas + openpyxl (lectura de Excel)
- ReportLab + pypdf (generacion y union de PDF)
- HTML, CSS y JavaScript sin framework para la interfaz

## Como se ejecuta

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn api:app --reload
```

Abre http://127.0.0.1:8000 en el navegador.

El repositorio trae lo necesario para probarlo sin ningun dato del hospital:

| Archivo | Para que sirve |
|---|---|
| `plantilla_ejemplo.pdf` | Formato en blanco con la misma estructura del oficial (misma geometria), **sin logo ni datos de la institucion**. El motor la usa automaticamente cuando no encuentra la plantilla institucional. |
| `base_datos/Base_Enfermeros_EJEMPLO.xlsx` | Tres enfermeros ficticios para probar el buscador por nombre o cedula. |

Para usar tu propio formato institucional: copia el PDF en la carpeta `reporte_final/` con el
nombre `formato horas institucional.pdf`. El motor lo toma con prioridad sobre la plantilla de
ejemplo. Para usar tu base real de enfermeros: deja `base_datos/Base_Enfermeros.xlsx` con las
columnas `ENFERMEROS`, `CEDULA_DE_CIUDADANIA` y `Area_De_Servicio` (esa carpeta esta en
`.gitignore`, no se publica).

### Modo masivo: la clave va por variable de entorno

La clave **no** esta en el codigo. Se define antes de arrancar el servidor:

```bash
# Windows (PowerShell)
$env:REPORTE_HORAS_CLAVE_MASIVO = "tu_clave"

# Linux / macOS
export REPORTE_HORAS_CLAVE_MASIVO="tu_clave"
```

Si la variable no esta definida, el modo masivo queda deshabilitado y el resto de la aplicacion
funciona igual.

## Estructura

```
api.py                 Servidor FastAPI y rutas
engine.py              Logica de negocio (lectura de Excel y armado de turnos)
pdf_manager.py         Generacion y union de PDFs con ReportLab
config_coordenadas.py  Posiciones de los campos dentro del PDF
plantilla_ejemplo.pdf  Formato en blanco para probar
static/                Interfaz web (HTML, CSS y JavaScript)
base_datos/            Base de ejemplo (la real no se publica)
```

## Nota sobre los datos

Este repositorio no contiene datos del hospital ni del personal: la base de datos de
enfermeros, los PDF generados, los registros de bitacora y las firmas digitales estan
excluidos a proposito (ver `.gitignore`). La plantilla que viaja aqui es una copia en blanco
del formato, sin el logo, el NIT ni los datos de contacto de la institucion. Los archivos de
ejemplo que se usan para probar son ficticios.

## Autor

Jorge Eliecer Laguna Arenas - Enfermero y desarrollador web en formacion
(Tecnologo en Analisis y Desarrollo de Software, SENA).
