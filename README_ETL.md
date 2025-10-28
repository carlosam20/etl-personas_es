# ETL (pandas-only)

## Archivos
- etl_config.py
- extract.py
- transform.py
- load.py
- validate.py
- etl_pipeline.py

## Uso rápido
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install "pandas>=2.2,<3.0"

# Coloca tus CSV UTF-8 en ./data/
python etl_pipeline.py
```
Salidas:
- data/clean/*.csv
- data/clean_unique/*.csv
- data/clean_rejected/*_rejected.csv
- data/combined.csv
- data/combined_unique.csv
- data/rejected.csv
- data/validation/*.csv
