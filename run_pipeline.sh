#!/usr/bin/env bash
# Runs the whole pipeline: scrape -> clean.
#
#   ./run_pipeline.sh                  scrapes the cities in config.yaml, then cleans everything
#   ./run_pipeline.sh --clean-only     skips scraping; rebuilds data/processed/ from data/raw/
#                                      (reproduces the submitted dataset)
#   ./run_pipeline.sh --scrape-only    scrapes but does not clean
#   ./run_pipeline.sh --config other.yaml
#   ./run_pipeline.sh --setup          creates .venv and installs requirements.txt first
#
# Settings (cities, max listings, dates...) live in config.yaml.

set -euo pipefail

cd "$(dirname "$0")"

DO_SCRAPE=1
DO_CLEAN=1
DO_SETUP=0
CONFIG="config.yaml"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --clean-only)  DO_SCRAPE=0 ;;
    --scrape-only) DO_CLEAN=0 ;;
    --setup)       DO_SETUP=1 ;;
    --config)      CONFIG="${2:?--config needs a file}"; shift ;;
    -h|--help)     sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1 (see --help)" >&2; exit 2 ;;
  esac
  shift
done

if [[ ! -f "$CONFIG" ]]; then
  echo "Config file not found: $CONFIG" >&2
  exit 2
fi

if [[ "$DO_SETUP" == 1 ]]; then
  echo "==> Creating .venv and installing requirements"
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
fi

# Uses the project virtualenv if it exists, otherwise whatever python3 is on PATH.
if [[ -x .venv/bin/python ]]; then
  PY=.venv/bin/python
else
  PY="${PYTHON:-python3}"
fi
echo "==> Using $($PY --version) at $PY, config: $CONFIG"

if [[ "$DO_SCRAPE" == 1 ]]; then
  echo "==> Step 1/2: scraping"
  # A failed city/platform is reported but does not stop the cleaning step.
  "$PY" scripts/scrape.py --config "$CONFIG" || echo "WARNING: some scrape jobs failed (see above); continuing"
fi

if [[ "$DO_CLEAN" == 1 ]]; then
  echo "==> Step 2/2: cleaning"
  "$PY" scripts/clean.py --config "$CONFIG"
fi

echo "==> Done"
