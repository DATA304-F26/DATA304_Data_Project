"""Reads config.yaml and fills in defaults, so scripts never hard-code cities or limits."""

from __future__ import annotations

import copy
import re
from datetime import date, timedelta
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config.yaml"

DEFAULTS: dict = {
    "scrape": {
        "platforms": ["airbnb", "vrbo"],
        "cities": ["Nashville, TN"],
        "max_listings": 100,
        "check_in": None,
        "days_until_check_in": 14,
        "nights": 5,
        "adults": 2,
        "airbnb_room_types": ["Entire home/apt"],
        "include_existing": False,
    },
    "clean": {
        "input_dirs": ["data/raw/airbnb", "data/raw/vrbo"],
        "output_csv": "data/processed/listings_clean.csv",
        "report": "data/processed/cleaning_report.md",
    },
    "paths": {"raw_dir": "data/raw"},
}
PLATFORMS = ("airbnb", "vrbo")


def _merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        elif v is not None:
            out[k] = v
    return out


def load_config(path: str | Path | None = None) -> dict:
    path = Path(path) if path else DEFAULT_CONFIG
    if not path.is_absolute():
        path = (Path.cwd() / path).resolve()
    user = {}
    if path.exists():
        user = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    cfg = _merge(DEFAULTS, user)
    validate(cfg)
    return cfg


def validate(cfg: dict) -> None:
    s = cfg["scrape"]
    bad = [p for p in s["platforms"] if p not in PLATFORMS]
    if bad:
        raise SystemExit(f"config: unknown platform(s) {bad}; allowed: {list(PLATFORMS)}")
    if not s["cities"]:
        raise SystemExit("config: scrape.cities is empty")
    if int(s["max_listings"]) < 1:
        raise SystemExit("config: scrape.max_listings must be >= 1")
    if int(s["nights"]) < 1:
        raise SystemExit("config: scrape.nights must be >= 1")


def stay_dates(scrape_cfg: dict) -> tuple[str, str]:
    """(check_in, check_out) as YYYY-MM-DD strings."""
    ci = scrape_cfg.get("check_in")
    start = date.fromisoformat(str(ci)) if ci else date.today() + timedelta(days=int(scrape_cfg["days_until_check_in"]))
    return start.isoformat(), (start + timedelta(days=int(scrape_cfg["nights"]))).isoformat()


def resolve(p: str | Path) -> Path:
    """Paths in the config are relative to the repo root."""
    p = Path(p)
    return p if p.is_absolute() else ROOT / p


def city_slug(city: str) -> str:
    """'New York, NY' -> 'new_york' (matches the raw file names)."""
    name = str(city).split(",")[0]
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
