"""Step 1 - Load raw files.

Reads every raw export (JSON, JSON Lines, or the flattened CSV that Apify exports) into a
list of dicts with the same nested shape, and tags each row with where it came from.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from .constants import NULL_STRINGS

RAW_SUFFIXES = {".json", ".jsonl", ".csv"}
# Nested fields whose keys can contain "/" themselves (e.g. the "Pool/Spa" category).
KEYED_LIST_FIELDS = {"amenitiesByCategory"}


def find_raw_files(input_dirs: list[str | Path]) -> list[Path]:
    """All raw files in the given folders (not recursive), sorted so runs are repeatable."""
    files: list[Path] = []
    for d in input_dirs:
        d = Path(d)
        if not d.exists():
            print(f"[load] warning: input folder {d} does not exist, skipping")
            continue
        files += [p for p in d.iterdir() if p.is_file() and p.suffix.lower() in RAW_SUFFIXES]
    return sorted(files)


def _scalar(v: str):
    """CSV cells are text; this turns 'true'/'false' into booleans and null markers into None."""
    s = v.strip()
    if s.lower() in NULL_STRINGS:
        return None
    if s.lower() in ("true", "false"):
        return s.lower() == "true"
    return v


def _listify(node):
    """Turns dicts whose keys are all 0..n into lists (bottom-up)."""
    if isinstance(node, dict):
        node = {k: _listify(v) for k, v in node.items()}
        if node and all(isinstance(k, str) and k.isdigit() for k in node):
            return [node[k] for k in sorted(node, key=int)]
    return node


def unflatten(flat: dict) -> dict:
    """{'host/name': 'Ann', 'amenities/0': 'Wifi'} -> {'host': {'name': 'Ann'}, 'amenities': ['Wifi']}"""
    out: dict = {}
    for key, raw in flat.items():
        value = _scalar(raw) if isinstance(raw, str) else raw
        if value is None:
            continue
        parts = str(key).split("/")
        if parts[0] in KEYED_LIST_FIELDS and len(parts) >= 3:
            parts = [parts[0], "/".join(parts[1:-1]), parts[-1]]
        node = out
        for p in parts[:-1]:
            nxt = node.get(p)
            if not isinstance(nxt, dict):
                nxt = node[p] = {}
            node = nxt
        node[parts[-1]] = value
    return _listify(out)


def read_raw_file(path: str | Path) -> list[dict]:
    path = Path(path)
    if path.suffix.lower() == ".csv":
        # dtype=str keeps long listing IDs exact (floats would round them).
        df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        return [unflatten(r) for r in df.to_dict(orient="records")]
    text = path.read_text(encoding="utf-8")
    try:
        data = json.loads(text)
        data = data if isinstance(data, list) else [data]
    except json.JSONDecodeError:  # JSON Lines
        data = [json.loads(line) for line in text.splitlines() if line.strip()]
    return [r for r in data if isinstance(r, dict)]


def file_metadata(path: Path) -> dict:
    """Facts encoded in the file name: dataset_<platform>_<city>[_<timestamp>].<ext>"""
    name = path.name
    meta: dict = {"_source_file": name, "_file_ts": None, "_platform_hint": None, "_city_slug": None}
    m = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{2})-(\d{2})-(\d{2})", name)
    if m:
        meta["_file_ts"] = f"{m.group(1)}T{m.group(2)}:{m.group(3)}:{m.group(4)}+00:00"
    m = re.match(r"dataset_(airbnb|vrbo)_([a-z_]+?)(?:_\d{4}-\d{2}-\d{2}.*)?\.\w+$", name)
    if m:
        meta["_platform_hint"], meta["_city_slug"] = m.group(1), m.group(2)
    return meta


def load_rows(paths: list[str | Path]) -> list[dict]:
    rows: list[dict] = []
    for path in paths:
        path = Path(path)
        meta = file_metadata(path)
        for r in read_raw_file(path):
            r.update(meta)
            rows.append(r)
    return rows
