#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate.py — Fase V: validaciones de datos (solo pandas + stdlib). Genera reportes CSV."""

from __future__ import annotations
from typing import Dict, List, Iterable
from pathlib import Path
import pandas as pd
import etl_config as C

def _append_row(rows: List[dict], dataset: str, check: str, status: str, details: str, offending_rows: int = 0):
    rows.append({
        "dataset": dataset,
        "check": check,
        "status": status,              # "OK" | "FAIL" | "SKIP"
        "offending_rows": int(offending_rows),
        "details": details,
    })

def _check_required_columns(df: pd.DataFrame, dataset: str, rules: dict, rows: List[dict]):
    required = rules.get("required_columns") or []
    if not required:
        _append_row(rows, dataset, "required_columns", "SKIP", "sin reglas")
        return
    missing = [c for c in required if c not in df.columns]
    if missing:
        _append_row(rows, dataset, "required_columns", "FAIL", f"Faltan columnas: {missing}")
    else:
        _append_row(rows, dataset, "required_columns", "OK", "Todas presentes")

def _check_dtypes(df: pd.DataFrame, dataset: str, rules: dict, rows: List[dict]):
    spec = rules.get("dtypes") or {}
    if not spec:
        _append_row(rows, dataset, "dtypes", "SKIP", "sin reglas")
        return
    mismatches = []
    for col, expected in spec.items():
        if col in df.columns:
            actual = str(df[col].dtype)
            if actual != str(expected):
                mismatches.append(f"{col}: esperado {expected}, real {actual}")
        else:
            mismatches.append(f"{col}: columna ausente")
    if mismatches:
        _append_row(rows, dataset, "dtypes", "FAIL", "; ".join(mismatches))
    else:
        _append_row(rows, dataset, "dtypes", "OK", "Tipos correctos" )

def _check_not_null(df: pd.DataFrame, dataset: str, rules: dict, rows: List[dict]):
    cols = rules.get("not_null") or []
    if not cols:
        _append_row(rows, dataset, "not_null", "SKIP", "sin reglas")
        return
    bad = {}
    for c in cols:
        if c in df.columns:
            n = int(df[c].isna().sum())
            if n > 0:
                bad[c] = n
        else:
            bad[c] = "columna ausente"
    if bad:
        _append_row(rows, dataset, "not_null", "FAIL", f"nulos/ausentes: {bad}", sum(v for v in bad.values() if isinstance(v, int)))
    else:
        _append_row(rows, dataset, "not_null", "OK", "Sin nulos en columnas obligatorias" )

def _check_primary_keys(df: pd.DataFrame, dataset: str, rules: dict, rows: List[dict]):
    keys: List[List[str]] = rules.get("primary_keys") or []
    if not keys:
        _append_row(rows, dataset, "primary_keys", "SKIP", "sin reglas")
        return
    any_fail = False
    details_list = []
    offenders_sum = 0
    for key in keys:
        missing = [c for c in key if c not in df.columns]
        if missing:
            any_fail = True
            details_list.append(f"{key}: columnas ausentes {missing}")
            continue
        dup_count = int(df.duplicated(subset=key, keep=False).sum())
        null_any = int(df[key].isna().any(axis=1).sum())
        if dup_count > 0 or null_any > 0:
            any_fail = True
            offenders_sum += max(dup_count, null_any)
            details_list.append(f"{key}: duplicados={dup_count}, filas_con_null_en_clave={null_any}")
        else:
            details_list.append(f"{key}: OK")
    _append_row(rows, dataset, "primary_keys", "FAIL" if any_fail else "OK", "; ".join(details_list), offenders_sum)

def _check_value_ranges(df: pd.DataFrame, dataset: str, rules: dict, rows: List[dict]):
    ranges: Dict[str, dict] = rules.get("value_ranges") or {}
    if not ranges:
        _append_row(rows, dataset, "value_ranges", "SKIP", "sin reglas")
        return
    issues = []
    offenders = 0
    for col, rr in ranges.items():
        if col not in df.columns:
            issues.append(f"{col}: columna ausente")
            continue
        series = df[col]
        if "min" in rr:
            cnt = int((series < rr["min"]).sum())
            if cnt > 0:
                issues.append(f"{col} < {rr['min']} → {cnt}")
                offenders += cnt
        if "max" in rr:
            cnt = int((series > rr["max"]).sum())
            if cnt > 0:
                issues.append(f"{col} > {rr['max']} → {cnt}")
                offenders += cnt
    if issues:
        _append_row(rows, dataset, "value_ranges", "FAIL", "; ".join(issues), offenders)
    else:
        _append_row(rows, dataset, "value_ranges", "OK", "Dentro de rangos" )

def _check_allowed_values(df: pd.DataFrame, dataset: str, rules: dict, rows: List[dict]):
    allowed: Dict[str, Iterable] = rules.get("allowed_values") or {}
    if not allowed:
        _append_row(rows, dataset, "allowed_values", "SKIP", "sin reglas")
        return
    issues = []
    offenders = 0
    for col, values in allowed.items():
        if col not in df.columns:
            issues.append(f"{col}: columna ausente")
            continue
        mask = ~df[col].isin(list(values)) & ~df[col].isna()
        cnt = int(mask.sum())
        if cnt > 0:
            offenders += cnt
            bad_vals = list(pd.unique(df.loc[mask, col]))
            issues.append(f"{col}: valores no permitidos {bad_vals[:10]}{'...' if len(bad_vals)>10 else ''}")
    if issues:
        _append_row(rows, dataset, "allowed_values", "FAIL", "; ".join(issues), offenders)
    else:
        _append_row(rows, dataset, "allowed_values", "OK", "Dominios válidos" )

def validate_dataset(name: str, df: pd.DataFrame, rules: dict) -> pd.DataFrame:
    """Valida un dataset individual contra sus `rules`. Devuelve DataFrame de reporte."""
    rows: List[dict] = []
    _check_required_columns(df, name, rules, rows)
    _check_dtypes(df, name, rules, rows)
    _check_not_null(df, name, rules, rows)
    _check_primary_keys(df, name, rules, rows)
    _check_value_ranges(df, name, rules, rows)
    _check_allowed_values(df, name, rules, rows)
    return pd.DataFrame(rows, columns=["dataset", "check", "status", "offending_rows", "details"])

def validate_all(dfs: Dict[str, pd.DataFrame], rules_map: Dict[str, dict] = C.VALIDATION_RULES) -> pd.DataFrame:
    """Ejecuta validaciones sobre todos los DF. Devuelve reporte consolidado."""
    reports = []
    for name, df in dfs.items():
        rules = rules_map.get(name, {})
        rep = validate_dataset(name, df, rules)
        reports.append(rep)
    if not reports:
        return pd.DataFrame(columns=["dataset", "check", "status", "offending_rows", "details"])
    report = pd.concat(reports, ignore_index=True)
    # Guardado
    C.VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    report.to_csv(C.INDIVIDUAL_REPORT, index=False, encoding="utf-8")
    print(f"[validate] Reporte individual guardado: {C.INDIVIDUAL_REPORT.resolve()}")
    return report

def validate_combined(name: str, df: pd.DataFrame, rules: dict | None = None) -> pd.DataFrame:
    """Valida el DataFrame combinado. Usa `rules` si se proporcionan, si no intenta VALIDATION_RULES['__combined__']."""
    if df is None or df.empty:
        return pd.DataFrame([{
            "dataset": name, "check": "exists", "status": "FAIL", "offending_rows": 0, "details": "DataFrame combinado vacío"
        }])
    if rules is None:
        rules = C.VALIDATION_RULES.get("__combined__", {})
    rep = validate_dataset(name, df, rules)
    C.VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    rep.to_csv(C.COMBINED_REPORT, index=False, encoding="utf-8")
    print(f"[validate] Reporte combinado guardado: {C.COMBINED_REPORT.resolve()}")
    return rep

def fail_if_needed(report: pd.DataFrame) -> None:
    """Lanza AssertionError si VALIDATION_FAIL_FAST está activo y existe algún FAIL."""
    if not C.VALIDATION_ENABLED:
        return
    if report.empty:
        return
    if (report["status"] == "FAIL").any() and C.VALIDATION_FAIL_FAST:
        fails = report[report["status"] == "FAIL"]
        raise AssertionError(f"Validación fallida en {len(fails)} check(s). Revise los reportes en {C.VALIDATION_DIR.resolve()}.")
