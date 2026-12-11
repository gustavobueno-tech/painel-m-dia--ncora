#!/usr/bin/env bash
# Atualiza o painel. Uso: pipeline/run.sh PASTA_COM_AS_PLANILHAS
# A pasta deve ter: "Relatório de Mídia - MKT DIGITAL.xlsx", "Relatório de Mídia - MKT DIGITAL (Vendas Newcon).xlsx"
# e um ou mais arquivos com "Vendas SWR" no nome (vendas e, se houver, a base de leads).
set -euo pipefail
IN="$(cd "$1" && pwd)/"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"
cp "$REPO"/pipeline/*.py "$REPO"/pipeline/*.js "$REPO"/pipeline/*.css "$REPO"/pipeline/*.txt "$REPO"/pipeline/*.csv "$REPO"/pipeline/page.html "$WORK"/
cd "$WORK"
python3 -c "import python_calamine" 2>/dev/null || pip install -q --break-system-packages python-calamine
python3 -c "import rapidfuzz" 2>/dev/null || pip install -q --break-system-packages rapidfuzz
export BI_SRC="$IN"
python3 load.py && python3 refresh_media.py && python3 match.py && python3 build.py >/dev/null && python3 ckb_est.py
cp newcon__Base_Newcon.pkl newcon2.pkl
python3 export_core.py && python3 build_creatives.py && python3 build_planos.py >/dev/null && python3 finalize_planos.py
python3 datas.py && python3 build_standalone.py
python3 checks.py
cp index.html "$REPO/site/index.html"
echo "OK: $REPO/site/index.html"
