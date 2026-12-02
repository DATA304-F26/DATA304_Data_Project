#!/usr/bin/env python3
"""Cleans every raw file in the configured folders into data/processed/.

    python scripts/clean.py                     # uses config.yaml
    python scripts/clean.py --config my.yaml
    python scripts/clean.py --inputs data/raw/airbnb --output out.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.cleaning import run  # noqa: E402
from src.config import load_config, resolve  # noqa: E402


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", help="settings file (default: config.yaml)")
    ap.add_argument("--inputs", nargs="+", help="raw folders to clean (overrides clean.input_dirs)")
    ap.add_argument("--output", help="processed CSV path (overrides clean.output_csv)")
    ap.add_argument("--report", help="report path (overrides clean.report)")
    args = ap.parse_args(argv)

    cfg = load_config(args.config)
    c = cfg["clean"]
    run(input_dirs=[resolve(d) for d in (args.inputs or c["input_dirs"])],
        output_csv=resolve(args.output or c["output_csv"]),
        report_path=resolve(args.report or c["report"]),
        known_cities=cfg["scrape"]["cities"])


if __name__ == "__main__":
    main()
