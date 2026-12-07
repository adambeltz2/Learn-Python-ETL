#!/usr/bin/env bash
# Rebuild every copy of the course from the Markdown, then refresh the zip.
# Requires: python3 with `markdown` installed, and `zip`.
set -euo pipefail
cd "$(dirname "$0")/.."

PY=${PYTHON:-python3}
"$PY" _build/build.py

rm -f etl-course.zip
zip -qr etl-course.zip etl-course \
  -x "*/__pycache__/*" "*/.pytest_cache/*" "*/.ruff_cache/*" "*/data/*"

printf 'zip: %s bytes\n' "$(wc -c < etl-course.zip)"
