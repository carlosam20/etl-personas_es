#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""load.py — Fase L: guardado en disco (CSV UTF-8) usando solo pandas."""

from __future__ import annotations
from pathlib import Path
from typing import Dict
import pandas as pd

import etl_config as C

def save_dataframe_csv(df: pd.DataFrame, path: Path) -> None:
    """Guarda un DataFrame en CSV (utf-8) sin índice."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8")
    print(f"[load] Guardado CSV: {path.resolve()} | filas={len(df)} cols={len(df.columns)}")

def save_many_csv(dfs: Dict[str, pd.DataFrame], base_dir: Path = C.DATA_DIR) -> None:
    """Guarda cada DataFrame en un CSV independiente dentro de `base_dir/clean/`."""
    if not dfs:
        print("[load] No hay DataFrames para guardar.")
        return
    target_dir = base_dir / "clean"
    target_dir.mkdir(parents=True, exist_ok=True)
    for name, df in dfs.items():
        if df is None or df.empty:
            continue
        save_dataframe_csv(df, target_dir / f"{name}.csv")

def save_many_unique_csv(dfs: Dict[str, pd.DataFrame], base_dir: Path = C.CLEAN_UNIQUE_DIR) -> None:
    """Guarda datasets deduplicados (por dataset) en `base_dir/*.csv`."""
    if not dfs:
        print("[load] No hay DF deduplicados por dataset para guardar.")
        return
    base_dir.mkdir(parents=True, exist_ok=True)
    for name, df in dfs.items():
        if df is None or df.empty:
            continue
        save_dataframe_csv(df, base_dir / f"{name}.csv")

def save_many_rejected_csv(dfs: Dict[str, pd.DataFrame], base_dir: Path = C.CLEAN_REJECTED_DIR) -> None:
    """Guarda duplicados rechazados por dataset en `base_dir/{name}_rejected.csv`."""
    if not dfs:
        print("[load] No hay duplicados por dataset para guardar.")
        return
    base_dir.mkdir(parents=True, exist_ok=True)
    for name, df in dfs.items():
        if df is None or df.empty:
            continue
        save_dataframe_csv(df, base_dir / f"{name}_rejected.csv")

def save_combined_csv(df: pd.DataFrame, base_dir: Path = C.DATA_DIR, filename: str = C.COMBINED_FILENAME) -> None:
    """Guarda el DataFrame combinado en `base_dir/filename` (utf-8) si no está vacío."""
    if df is None or df.empty:
        print("[load] DataFrame combinado vacío; no se guarda archivo.")
        return
    save_dataframe_csv(df, base_dir / filename)

def save_combined_unique_csv(df: pd.DataFrame, base_dir: Path = C.DATA_DIR, filename: str = C.COMBINED_UNIQUE_FILENAME) -> None:
    """Guarda el DataFrame deduplicado (válidos) en `base_dir/filename` (utf-8) si no está vacío."""
    if df is None or df.empty:
        print("[load] DataFrame deduplicado vacío; no se guarda archivo.")
        return
    save_dataframe_csv(df, base_dir / filename)

def save_rejected_csv(df: pd.DataFrame, base_dir: Path = C.DATA_DIR, filename: str = C.REJECTED_FILENAME) -> None:
    """Guarda los duplicados (rechazados) en `base_dir/filename` (utf-8) si existen."""
    if df is None or df.empty:
        print("[load] No hay duplicados para guardar.")
        return
    save_dataframe_csv(df, base_dir / filename)
