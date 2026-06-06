#!/usr/bin/env bash
set -e
python -m pip install -r requirements.txt
python src/ingestion/excel_data_loader.py
python src/ingestion/form_data_loader.py || true
streamlit run src/dashboard/app.py
