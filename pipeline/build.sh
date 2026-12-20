#!/bin/bash
# Rebuild everything from the parsed papers into ../docs (the GitHub Pages site).
set -e
cd "$(dirname "$0")"
python3 scripts/build_prelims.py      # registry + data/parsed -> data/q_prelims.json, a_prelims.json
python3 scripts/official_keys.py      # data/official_keys.tsv -> data/a_official.json
python3 scripts/build_mains.py | tail -1
python3 scripts/build_app_data.py | tail -c 160; echo
python3 scripts/build_pdfs.py > /dev/null && echo "subject PDFs rebuilt"
python3 scripts/build_site.py
