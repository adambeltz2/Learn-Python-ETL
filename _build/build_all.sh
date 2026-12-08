#!/usr/bin/env bash
# Rebuild every copy of the course from the Markdown, then refresh the zip.
# Requires: python3 with `markdown` installed. The zip is built in Python so
# this script also runs on Windows, where `zip` is not installed.
set -euo pipefail
cd "$(dirname "$0")/.."

PY=${PYTHON:-python3}
"$PY" _build/build.py
"$PY" _build/make_zip.py
