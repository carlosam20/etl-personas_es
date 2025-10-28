#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""etl_pipeline.py — Orquestación ETL con módulos extract/transform/load/validate usando solo pandas.
- Sin argumentos en CLI: ajusta parámetros en etl_config.py"""

from __future__ import annotations
import sys
import traceback
import pandas as pd

import etl_config as C
from extract import extract_all
from transform import transform_all, combine_compatible, postprocess_combined, split_duplicates, dedup_each
from load import save_many_csv, save_combined_csv, save_combined_unique_csv, save_rejected_csv, save_many_unique_csv, save_many_rejected_csv
from validate import validate_all, validate_combined, fail_if_needed

def summarize(dfs: dict[str, pd.DataFrame], sample_rows: int = C.SAMPLE_ROWS_TO_SHOW) -> None:
    """Resumen por dataset: shape, dtypes y primeras filas."""
    if not dfs:
        print("[summary] Sin DataFrames cargados.")
        return
    print(f"[summary] Datasets cargados: {len(dfs)}\n{'='*60}")
    for name, df in dfs.items():
        print(f"[{name}] shape={df.shape}")
        print("dtypes:")
        print(df.dtypes.to_string())
        print("\npreview:")
        print(df.head(sample_rows).to_string(index=False))
        print("-" * 60)

def main() -> dict[str, pd.DataFrame]:
    """Flujo ETL:
      1) E: leer CSVs de ./data
      2) T: limpieza básica + deduplicación por dataset + combinación
      3) V: validación (individual y combinado)
      4) D: deduplicación del combinado (según configuración)
      5) L: guardar resultados
    Devuelve el dict de DataFrames limpios.
    """
    try:
        # E — Extract
        raw = extract_all(C.DATA_DIR, C.GLOB_PATTERN)

        # T — Transform
        cleaned = transform_all(raw)
        # Deduplicación por dataset (antes del combine)
        unique_each, rejected_each = dedup_each(cleaned)
        summarize(unique_each, C.SAMPLE_ROWS_TO_SHOW)

        combined = combine_compatible(unique_each, how=C.COMBINE_MODE)
        combined = postprocess_combined(combined)

        # V — Validate
        if C.VALIDATION_ENABLED:
            report_ind = validate_all(unique_each, C.VALIDATION_RULES)
            fail_if_needed(report_ind)
            if C.COMBINE_MODE is not None:
                rep_comb = validate_combined("__combined__", combined, C.VALIDATION_RULES.get("__combined__"))
                fail_if_needed(rep_comb)

        # D — Deduplicate combinado
        unique_df, rejected_df = split_duplicates(combined)

        # L — Load
        save_many_csv(cleaned, C.DATA_DIR)
        save_many_unique_csv(unique_each, C.CLEAN_UNIQUE_DIR)
        save_many_rejected_csv(rejected_each, C.CLEAN_REJECTED_DIR)
        save_combined_csv(combined, C.DATA_DIR, C.COMBINED_FILENAME)
        save_combined_unique_csv(unique_df, C.DATA_DIR, C.COMBINED_UNIQUE_FILENAME)
        save_rejected_csv(rejected_df, C.DATA_DIR, C.REJECTED_FILENAME)

        return cleaned
    except Exception:
        print(f"[ERROR][pipeline] {traceback.format_exc()}", file=sys.stderr)
        return {}

if __name__ == "__main__":
    main()
