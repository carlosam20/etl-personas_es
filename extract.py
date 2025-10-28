#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extract.py — Fase E: listar y leer CSVs desde ./data usando solo pandas."""

from __future__ import annotations
from pathlib import Path
import traceback
import sys
import pandas as pd

import etl_config as C  # configuración global (sin CLI)

def list_csv_paths(data_dir: Path = C.DATA_DIR, pattern: str = C.GLOB_PATTERN) -> list[Path]:
    """Devuelve la lista de rutas a CSV en `data_dir` que cumplan `pattern`."""
    if not data_dir.exists() or not data_dir.is_dir():
        raise FileNotFoundError(f"La carpeta {data_dir.resolve()} no existe o no es un directorio.")
    return sorted(data_dir.glob(pattern))

def build_read_kwargs(file_name: str) -> dict:
    """Construye kwargs de lectura específicos por archivo desde C.FILE_HINTS
    y aplica los defaults globales (encoding/NA/low_memory)."""
    hints = C.FILE_HINTS.get(file_name, {})
    kwargs = {
        "encoding": C.ENCODING,
        "na_values": C.NA_VALUES,
        "keep_default_na": C.KEEP_DEFAULT_NA,
        "low_memory": C.LOW_MEMORY,
    }
    # Permite override por archivo para sep/decimal/parse_dates/dtype/usecols…
    for k in ("dtype", "parse_dates", "sep", "decimal", "usecols"):
        if k in hints:
            kwargs[k] = hints[k]
    return kwargs

def read_csv_file(path: Path) -> pd.DataFrame:
    """Lee un CSV a DataFrame usando pandas.read_csv con kwargs de configuración."""
    kwargs = build_read_kwargs(path.name)
    df = pd.read_csv(path, **kwargs)
    return df

def extract_all(data_dir: Path = C.DATA_DIR, pattern: str = C.GLOB_PATTERN) -> dict[str, pd.DataFrame]:
    """E — Extrae todos los CSV de `data_dir` que cumplan `pattern`.
    Retorna dict {nombre_sin_ext: DataFrame bruto}."""
    result: dict[str, pd.DataFrame] = {}
    paths = list_csv_paths(data_dir, pattern)

    if not paths:
        print(f"[extract] No se encontraron CSV en {data_dir.resolve()!s} con patrón {pattern!r}")
        return result

    for p in paths:
        try:
            df = read_csv_file(p)
            result[p.stem] = df
        except Exception:
            print(f"[ERROR][extract] Fallo al leer {p.name}:\n{traceback.format_exc()}", file=sys.stderr)
    return result
