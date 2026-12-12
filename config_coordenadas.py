# Configuración del generador de reportes de horas
# Las coordenadas están en puntos (72 puntos = 1 pulgada)
# Si cambia el formato del PDF, acá se ajustan las posiciones.

CONFIG = {
    # --- Posiciones en el PDF ---
    "encabezado": {
        "mes_reportado": (147.33, 682.05),
        "nombre": (185.0, 668.25),
        "cedula": (80.0, 115.0),
    },

    # Tabla de turnos: una fila por día, de 1 a 31
    "turnos": {
        "x_jornada": 85.0,
        "x_servicio": 165.0,
        "x_horas": 275.0,
        # Columna "Vo.Bo." del formato. Se usa cuando un turno se marca como extra.
        "x_vobo": 315.0,
        "y_inicio": 642.67,
        "y_decremento": 12.2246,
    },

    "totales": {
        "total_horas_tabla": (272, 264),
        "total_horas_resumen": (390, 160),
    },

    "posiciones_firma": (80, 130),

    # --- Códigos de turno ---
    # Lo que escribís en pantalla va en MAYÚSCULAS y se busca acá.
    "turnos_disponibles": {
        "D": {"nombre": "DIA", "horas": 12},
        "N": {"nombre": "NOCHE", "horas": 12},
        "M": {"nombre": "MAÑANA", "horas": 6},
        "T": {"nombre": "TARDE", "horas": 6},
        "MN": {"nombre": "MÑ/NOCHE", "horas": 18},
    },

    "servicio_default": "URG ADULTOS",

    # --- Tu firma ---
    # Este es el archivo que se estampa en los reportes (x, y) = dónde cae en el PDF.
    # Para cambiar de firma, poné acá el nombre de otro archivo de la carpeta.
    "firma": "firmas_digitales/firma jorge sin fondo.png",

    # --- Carpetas ---
    "carpeta_firmas": "firmas_digitales",
    "carpeta_reportes": "reportes_generados",
    "carpeta_template": "reporte_final",
    "carpeta_base_datos": "base_datos",
    "carpeta_temporales": "temp_uploads",
    "archivo_template": "formato horas institucional.pdf",
    # Plantilla neutra (sin logo ni datos de la institucion) que viaja con el repo.
    # Se usa cuando no esta la plantilla institucional.
    "archivo_template_ejemplo": "plantilla_ejemplo.pdf",
    "archivo_base_datos": "Base_Enfermeros.xlsx",
    # Base de ejemplo con datos ficticios (la real no se publica).
    "archivo_base_datos_ejemplo": "Base_Enfermeros_EJEMPLO.xlsx",
}
