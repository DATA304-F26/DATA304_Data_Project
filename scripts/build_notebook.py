"""Rebuilds notebooks/pipeline.ipynb from the src/ modules so the notebook never drifts from the scripts.

It is run after any file in src/cleaning/ changes:  python scripts/build_notebook.py
"""
import re, sys
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parent.parent
def body(rel, drop_patterns=()):
    src = (ROOT / rel).read_text()
    src = re.sub(r'^"""[\s\S]*?"""\n', "", src, count=1)            # module docstring
    src = re.sub(r"^from __future__ import annotations\n", "", src, flags=re.M)
    src = re.sub(r"^from \.[\w.]* import \([\s\S]*?\)\n", "", src, flags=re.M)  # multi-line relative imports
    src = re.sub(r"^from \.[\w.]* import .*\n", "", src, flags=re.M)
    src = re.sub(r"^(import|from) [\w.]+.*\n", "", src, flags=re.M)  # std/3rd-party imports live in the setup cell
    for p in drop_patterns:
        src = re.sub(p, "", src, flags=re.M)
    return src.strip() + "\n"

def doc(rel):
    m = re.match(r'^"""([\s\S]*?)"""', (ROOT / rel).read_text())
    return m.group(1).strip() if m else ""

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
md("""# Airbnb & Vrbo listings: scrape → clean pipeline (notebook version)

This notebook runs the same steps as `./run_pipeline.sh`, top to bottom, with all of the
cleaning code shown inline. The script and module versions live in `scripts/` and `src/cleaning/`;
this notebook was generated from that same code, so the output is identical.

**Settings come from `config.yaml`** in the project root (cities, max listings, dates, paths).
Settings are changed in that file, not in this notebook.

| Step | Section | Module in `src/` |
|---|---|---|
| 0 | Setup & settings | `config.py` |
| 1 | Scrape (optional, off by default) | `run_scrape.py`, `parsers/` |
| 2 | Lookup tables | `cleaning/constants.py` |
| 3 | Load raw files | `cleaning/load.py` |
| 4 | Value parsers | `cleaning/parse.py` |
| 4b | Match amenities to the common list (fuzzy + spaCy) | `cleaning/amenity_match.py` |
| 5 | Transform one listing | `cleaning/transform.py` |
| 6 | Data-quality checks | `cleaning/quality.py` |
| 7 | Integration & validation checks | `cleaning/validate.py` |
| 8 | Build the final table & save | `cleaning/pipeline.py` |
| 9 | Quick look at the result | |"""),
md("## 0. Setup & settings"),
code("""import copy
import difflib
import html
import json
import math
import os
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import pandas as pd
import yaml
from rapidfuzz import fuzz, process

# Project root = the folder that holds config.yaml (works whether Jupyter starts in notebooks/ or the root).
ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / "config.yaml").exists())
CONFIG_PATH = ROOT / "config.yaml"

# Step 1 (scraping) hits the live websites and adds new raw files, so it is off by default.
RUN_SCRAPE = False
print("Project root:", ROOT)"""),
code(body("src/config.py", [r"^ROOT = .*\n", r"^DEFAULT_CONFIG = .*\n"]).replace("Path(path) if path else DEFAULT_CONFIG", "Path(path) if path else CONFIG_PATH")
     + "\n\ncfg = load_config(CONFIG_PATH)\nprint(json.dumps(cfg, indent=2, default=str))"),
md("""## 1. Scrape (optional)

Setting `RUN_SCRAPE = True` in the setup cell collects new listings for every platform × city in
`config.yaml`. New raw files are written to `data/raw/<platform>/`. Vrbo needs `VRBO_PROXY_URL` in `.env`.

The scrapers themselves (`src/parsers/`) are large HTTP/GraphQL clients, so they are imported rather
than copied here. Jupyter already runs an event loop, so the jobs are awaited directly."""),
code("""if RUN_SCRAPE:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from src.run_scrape import ScrapeJob, existing_ids, scrape_airbnb, scrape_vrbo

    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    proxy = os.environ.get("VRBO_PROXY_URL") or None

    s = cfg["scrape"]
    check_in, check_out = stay_dates(s)
    raw_dir = resolve(cfg["paths"]["raw_dir"])
    for platform in s["platforms"]:
        if platform == "vrbo" and not proxy:
            print("[vrbo] skipped: VRBO_PROXY_URL is not set")
            continue
        for city in s["cities"]:
            job = ScrapeJob(platform=platform, city=city, limit=int(s["max_listings"]), checkin=check_in,
                            checkout=check_out, adults=int(s["adults"]), room_types=s["airbnb_room_types"],
                            proxy=proxy, include_existing=bool(s["include_existing"]), raw_dir=raw_dir)
            skip = set() if job.include_existing else existing_ids(platform, raw_dir)
            fn = scrape_airbnb if platform == "airbnb" else scrape_vrbo
            try:
                rows = await fn(job, skip)
            except Exception as exc:
                print(f"[{platform}] {city}: FAILED - {exc}")
                continue
            if not rows:
                print(f"[{platform}] {city}: no new listings")
                continue
            scraped_at = datetime.now(timezone.utc)
            for r in rows:
                r.update(search_city=city, check_in=check_in, check_out=check_out,
                         scraped_at=scraped_at.isoformat(timespec="seconds"))
            out = raw_dir / platform / f"dataset_{platform}_{city_slug(city)}_{scraped_at:%Y-%m-%d_%H-%M-%S}.json"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"[{platform}] {city}: wrote {len(rows)} rows -> {out.relative_to(ROOT)}")
else:
    print("Scraping skipped (RUN_SCRAPE = False). Cleaning the raw files already in data/raw/.")"""),
]
sections = [
    ("2. Lookup tables", "src/cleaning/constants.py"),
    ("3. Load raw files", "src/cleaning/load.py"),
    ("4. Value parsers", "src/cleaning/parse.py"),
    ("4b. Match amenities to the common list", "src/cleaning/amenity_match.py"),
    ("5. Transform one listing", "src/cleaning/transform.py"),
    ("6. Data-quality checks", "src/cleaning/quality.py"),
    ("7. Integration & validation checks", "src/cleaning/validate.py"),
    ("8. Build the final table & save", "src/cleaning/pipeline.py"),
]
for title, rel in sections:
    cells.append(md(f"## {title}\n\n_Source: `{rel}`_\n\n{doc(rel)}"))
    cells.append(code(body(rel)))
    if rel.endswith("load.py"):
        cells.append(code("""raw_paths = find_raw_files([resolve(d) for d in cfg["clean"]["input_dirs"]])
raw_rows = load_rows(raw_paths)
print(f"{len(raw_paths)} raw files, {len(raw_rows)} raw rows")
raw_rows[0]"""))
    if rel.endswith("transform.py"):
        cells.append(code("""# Example: one raw Vrbo listing before and after cleaning
example = next(r for r in raw_rows if r.get("platform") == "vrbo")
pd.Series(clean_row(example, {city_slug(c): c for c in cfg["scrape"]["cities"]})).head(40)"""))
cells += [
code("""df = run(input_dirs=[resolve(d) for d in cfg["clean"]["input_dirs"]],
         output_csv=resolve(cfg["clean"]["output_csv"]),
         report_path=resolve(cfg["clean"]["report"]),
         known_cities=cfg["scrape"]["cities"])"""),
md("## 9. Quick look at the result"),
code("""df.info()"""),
code("""df.groupby(["platform", "market"])[["price_per_night", "rating_out_of_5", "bedrooms", "distance_to_center_km"]].median().round(2)"""),
code("""df.head()"""),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                                                  "language_info": {"name": "python"}})
nbf.write(nb, ROOT / "notebooks" / "pipeline.ipynb")
print("wrote notebooks/pipeline.ipynb with", len(cells), "cells")
