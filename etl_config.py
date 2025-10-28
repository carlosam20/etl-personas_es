#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations
from pathlib import Path

# === CONFIGURACIÓN GLOBAL (editar aquí) ===
DATA_DIR = Path("data")
GLOB_PATTERN = "*.csv"

# CSV: codificación UTF-8 con tolerancia a BOM
ENCODING = "utf-8-sig"
NA_VALUES = ["", "NA", "NaN", "null", "NULL"]
KEEP_DEFAULT_NA = True
LOW_MEMORY = False

# Resumen en consola
SAMPLE_ROWS_TO_SHOW = 5

# Transformaciones
TRIM_STRINGS = True          # aplicar strip() a columnas de texto
NORMALIZE_COLNAMES = True    # minúsculas, espacios→'_', sin signos raros

# Combinación: "strict" | "inner" | "outer" | None
# - None: no combinar
# - "strict": solo CSV con mismas columnas y orden (elige el grupo mayor si hay varios)
# - "inner": intersección de columnas
# - "outer": unión de columnas (faltantes → NaN)
COMBINE_MODE: str | None = "strict"

# Salidas
COMBINED_FILENAME = "combined.csv"          # se guardará en DATA_DIR/COMBINED_FILENAME
COMBINED_UNIQUE_FILENAME = "combined_unique.csv"
REJECTED_FILENAME = "rejected.csv"

# Reglas de deduplicación del combinado
# DEDUP_STRATEGY: 'auto' | 'id_rel' | 'all' | None
# - 'auto' (por defecto): usa 'id_rel' si existe; si no, usa todas las columnas excepto 'id'.
# - 'id_rel': fuerza usar la columna 'id_rel' como clave de duplicados (si no existe, cae en 'all').
# - 'all': usa todas las columnas excepto 'id'.
# - None: no elimina duplicados.
DEDUP_STRATEGY: str | None = "auto"

# Subconjuntos personalizados para deduplicación del combinado
# Ej.: DEDUP_COMBINED_SUBSET = ["dni"]
DEDUP_COMBINED_SUBSET: list[str] | None = ["dni"]

# === DEDUPLICACIÓN POR DATASET (fase T/D) ===
# Estrategia para eliminar duplicados en **cada dataset individual** (antes del combine).
# Valores: 'auto' | 'id' | 'all' | None
# - 'auto' (por defecto): usa 'dni' si existe; si no 'id'; si no, todas las columnas.
# - 'id'  : fuerza usar la columna 'id' (si no existe, cae en 'all').
# - 'all' : usa todas las columnas.
# - None  : no se deduplica por dataset.
DEDUP_EACH_STRATEGY: str | None = "auto"

# Mapa por dataset para clave de deduplicación (antes del combine)
# p.ej.: {"clientes": ["dni"], "ventas_2024": ["dni","producto_id"]}
DEDUP_EACH_SUBSET_MAP: dict[str, list[str]] = {}

# Salidas por dataset tras deduplicación
CLEAN_UNIQUE_DIR = DATA_DIR / "clean_unique"     # DF limpios y deduplicados por dataset
CLEAN_REJECTED_DIR = DATA_DIR / "clean_rejected" # duplicados por dataset

# === VALIDACIÓN (Bloque V) ===
VALIDATION_ENABLED = True        # activar/desactivar validación
VALIDATION_FAIL_FAST = True      # si hay FAIL, abortar carga (no escribir archivos)
VALIDATION_DIR = DATA_DIR / "validation"
INDIVIDUAL_REPORT = VALIDATION_DIR / "validation_report.csv"
COMBINED_REPORT = VALIDATION_DIR / "validation_report_combined.csv"

# Reglas de validación por dataset (por nombre de archivo sin extensión)
# Ejemplo:
# VALIDATION_RULES = {
#   "clientes": {
#       "required_columns": ["dni", "nombre"],
#       "primary_keys": [["dni"]],
#       "not_null": ["dni"],
#   },
#   "__combined__": {
#       "required_columns": ["dni"],
#       "primary_keys": [["dni"]],
#       "not_null": ["dni"],
#   }
# }
VALIDATION_RULES: dict[str, dict] = {}

# Pistas opcionales por archivo (clave = nombre exacto del archivo)
# Ej.: {"ventas_2024.csv": {"sep": ";", "decimal": ",", "parse_dates": ["fecha"], "dtype": {"cliente_id": "string"}}}
FILE_HINTS: dict[str, dict] = {}
