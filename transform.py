#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""transform.py — Fase T: limpieza básica, deduplicación y combinación con pd.concat (solo pandas)."""

from __future__ import annotations
from typing import Dict, List
import pandas as pd

import etl_config as C

def basic_clean(df: pd.DataFrame) -> pd.DataFrame:
    """Limpieza ligera y segura:
    - Elimina columnas totalmente vacías.
    - Normaliza nombres de columnas (opcional).
    - Trim de strings (opcional).
    """
    out = df.dropna(axis=1, how="all")  # elimina columnas completamente vacías

    if C.NORMALIZE_COLNAMES:
        out.columns = (
            pd.Index(out.columns)
            .map(str)
            .str.strip()
            .str.replace(r"\s+", "_", regex=True)
            .str.replace(r"[^\w\-]+", "", regex=True)
            .str.lower()
        )

    if C.TRIM_STRINGS:
        obj_cols = [c for c in out.columns if out[c].dtype.kind in ("O", "U") or str(out[c].dtype) == "string"]
        if obj_cols:
            out[obj_cols] = out[obj_cols].apply(lambda s: s.str.strip())

    return out

def transform_all(dfs: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """Aplica `basic_clean` a todos los DataFrames."""
    cleaned: Dict[str, pd.DataFrame] = {}
    for name, df in dfs.items():
        cleaned[name] = basic_clean(df)
    return cleaned

def combine_compatible(
    dfs: Dict[str, pd.DataFrame],
    how: str | None = C.COMBINE_MODE,
) -> pd.DataFrame:
    """Combina DataFrames "compatibles" según `how`:
      - None     : no combina → DataFrame vacío.
      - "strict" : concatena solo DF con **mismo conjunto y orden de columnas**.
                     Si hay varios esquemas, usa el grupo más numeroso y omite el resto (lo informa).
      - "inner"  : concatena por **intersección** de columnas comunes a todos (orden alfabético).
      - "outer"  : concatena por **unión** de columnas (faltantes→NaN; orden = primera aparición).
    """
    if not dfs or how is None:
        print("[transform][combine] Sin combinación (COMBINE_MODE=None o dfs vacío).")
        return pd.DataFrame()

    if how == "strict":
        groups: Dict[tuple[str, ...], List[pd.DataFrame]] = {}
        for name, df in dfs.items():
            key = tuple(df.columns.tolist())
            groups.setdefault(key, []).append(df)
        best_key, best_group = max(groups.items(), key=lambda kv: len(kv[1]))
        skipped = sum(len(v) for k, v in groups.items() if k != best_key)
        if skipped:
            print(f"[transform][combine] 'strict': usando {len(best_group)} CSV con columnas {list(best_key)}; omitidos {skipped}.")
        combined = pd.concat(best_group, ignore_index=True)
        return combined

    if how == "inner":
        common_cols = sorted(set.intersection(*(set(df.columns) for df in dfs.values())))
        if not common_cols:
            print("[transform][combine] Sin columnas comunes; no se puede combinar en 'inner'.")
            return pd.DataFrame()
        print(f"[transform][combine] 'inner': columnas comunes {common_cols}; combinados {len(dfs)} CSV.")
        return pd.concat([df[common_cols] for df in dfs.values()], ignore_index=True)

    if how == "outer":
        combined = pd.concat(list(dfs.values()), ignore_index=True, sort=False)
        cols: list[str] = []
        for df in dfs.values():
            for c in df.columns:
                if c not in cols:
                    cols.append(c)
        combined = combined.reindex(columns=cols)
        print(f"[transform][combine] 'outer': unión de columnas {cols}; combinados {len(dfs)} CSV.")
        return combined

    raise ValueError("COMBINE_MODE debe ser 'strict', 'inner', 'outer' o None.")

def postprocess_combined(df: pd.DataFrame) -> pd.DataFrame:
    """Asegura que el combinado tenga:
    - Columna 'id' secuencial desde 1.
    - La antigua columna 'id' (si existía) pasa a llamarse 'id_rel' y se conserva.
    - 'id' debe ser la **primera columna**.
    """
    if df is None or df.empty:
        return df

    out = df.copy()

    # Si ya existe 'id', renombrarla a 'id_rel' para preservar los identificadores originales
    if 'id' in out.columns:
        if 'id_rel' in out.columns:
            out = out.rename(columns={'id': 'id_rel_old'})
        else:
            out = out.rename(columns={'id': 'id_rel'})

    # Insertar nueva columna 'id' secuencial desde 1 como primera columna
    n = len(out)
    new_id = pd.Series(range(1, n + 1), index=out.index, name='id')
    out.insert(0, 'id', new_id)

    return out

def _resolve_dedup_subset(df: pd.DataFrame) -> list[str]:
    """Determina el subconjunto de columnas para detectar duplicados del **combinado**
    según C.DEDUP_COMBINED_SUBSET (si está definido) o C.DEDUP_STRATEGY."""
    strat = getattr(C, 'DEDUP_STRATEGY', 'auto')
    custom = getattr(C, 'DEDUP_COMBINED_SUBSET', None)
    cols = list(df.columns)
    cols_wo_id = [c for c in cols if c != 'id']  # nunca deduplicar por la nueva 'id' secuencial

    if custom:
        # usar el subconjunto personalizado si está definido
        return [c for c in custom if c in df.columns and c != 'id']
    if strat is None:
        return []  # sin deduplicación
    if strat == 'id_rel' and 'id_rel' in df.columns:
        return ['id_rel']
    if strat == 'all':
        return cols_wo_id
    # 'auto' por defecto
    if 'dni' in df.columns:
        return ['dni']
    return ['id_rel'] if 'id_rel' in df.columns else cols_wo_id

def split_duplicates(df: pd.DataFrame, subset: list[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separa duplicados y no duplicados del **combinado**.
    - Mantiene **una** ocurrencia (keep='first').
    - Devuelve (unique_df, rejected_df), ambos con las mismas columnas que `df`.
    - `subset`: columnas para determinar duplicados (por defecto, _resolve_dedup_subset_).
    """
    if df is None or df.empty:
        return df, pd.DataFrame(columns=df.columns if df is not None else None)

    use_subset = subset if (subset is not None and len(subset) > 0) else _resolve_dedup_subset(df)
    if use_subset == []:
        print("[transform][dedup] DEDUP_STRATEGY=None → sin eliminación de duplicados.")
        return df.copy(), pd.DataFrame(columns=df.columns)

    dup_mask = df.duplicated(subset=use_subset, keep='first')
    rejected = df[dup_mask].copy()
    unique = df[~dup_mask].copy()
    print(f"[transform][dedup] subset={use_subset} | duplicados eliminados={len(rejected)} | restantes={len(unique)}")
    return unique, rejected

def _resolve_dedup_each_subset(name: str, df: pd.DataFrame) -> list[str]:
    """Determina subset de columnas para deduplicar **cada dataset** según C.DEDUP_EACH_SUBSET_MAP
    o C.DEDUP_EACH_STRATEGY (prioriza 'dni' cuando exista en auto)."""
    strat = getattr(C, 'DEDUP_EACH_STRATEGY', 'auto')
    custom_map = getattr(C, 'DEDUP_EACH_SUBSET_MAP', {})
    if name in custom_map and custom_map[name]:
        return [c for c in custom_map[name] if c in df.columns]
    cols = list(df.columns)
    if strat is None:
        return []
    if strat == 'id' and 'id' in cols:
        return ['id']
    if strat == 'all':
        return cols
    # 'auto' por defecto
    if 'dni' in cols:
        return ['dni']
    return ['id'] if 'id' in cols else cols

def dedup_each(dfs: Dict[str, pd.DataFrame]) -> tuple[Dict[str, pd.DataFrame], Dict[str, pd.DataFrame]]:
    """Elimina duplicados en **cada** DataFrame del dict.
    - Mantiene la primera ocurrencia (keep='first').
    - subset según _resolve_dedup_each_subset_.
    - Devuelve (unique_map, rejected_map) con las mismas llaves.
    """
    unique_map: Dict[str, pd.DataFrame] = {}
    rejected_map: Dict[str, pd.DataFrame] = {}
    for name, df in dfs.items():
        if df is None or df.empty:
            unique_map[name] = df
            rejected_map[name] = df.iloc[0:0] if df is not None else pd.DataFrame()
            print(f"[transform][dedup_each] {name}: vacío → skip")
            continue
        subset = _resolve_dedup_each_subset(name, df)
        if subset == []:
            print(f"[transform][dedup_each] {name}: DEDUP_EACH_STRATEGY=None → sin deduplicación")
            unique_map[name] = df.copy()
            rejected_map[name] = df.iloc[0:0]
            continue
        mask = df.duplicated(subset=subset, keep='first')
        rejected = df[mask].copy()
        unique = df[~mask].copy()
        unique_map[name] = unique
        rejected_map[name] = rejected
        print(f"[transform][dedup_each] {name}: subset={subset} | duplicados={len(rejected)} | restantes={len(unique)}")
    return unique_map, rejected_map
