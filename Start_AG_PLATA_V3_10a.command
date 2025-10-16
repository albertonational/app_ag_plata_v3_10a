#!/bin/bash
echo "Iniciando AG Plata V3.10a…"
cd "$(dirname "$0")"
if [ -d ".venv" ]; then
  source ".venv/bin/activate"
fi
exec python -m streamlit run app_ag_plata_v3_10a.py