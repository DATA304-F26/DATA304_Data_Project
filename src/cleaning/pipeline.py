"""Step 4 - Build the final table.

load -> clean every row -> drop unusable rows -> de-duplicate -> order columns -> validate -> report.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .constants import HANDLED_FIELDS, OUTPUT_COLUMNS
from .load import find_raw_files, load_rows
from .parse import city_slug
from .quality import md_table, quality_notes
from .transform import clean_row
from .validate import validation_report

# Typed columns, so the CSV round-trips cleanly (integers stay integers even with blanks).
INT_COLUMNS = ["guests", "price_nights", "rating_scale", "reviews_count", "host_rating_count",
               "host_years_hosting", "amenities_count"]
BOOL_COLUMNS = ["is_exact_location", "is_discounted", "is_guest_favorite", "is_superhost",
                "host_is_verified", "pets_allowed"]


def unmapped_fields(raw: list[dict]) -> list[str]:
    seen = {k for r in raw for k in r if not k.startswith("_")}
    return sorted(seen - HANDLED_FIELDS)


def drop_unusable(df: pd.DataFrame, report: list[str]) -> pd.DataFrame:
    bad = df["id"].isna() | df["platform"].isna()
    report.append(f"| Rows dropped for missing platform or id | {int(bad.sum())} |")
    return df[~bad]


def deduplicate(df: pd.DataFrame, report: list[str]) -> pd.DataFrame:
    """Keeps one row per (platform, id): the most recent scrape, then the most complete row."""
    df = df.assign(_filled=df.notna().sum(axis=1))
    df = df.sort_values(["scraped_at", "_filled", "source_file"], ascending=[False, False, True],
                        na_position="last", kind="mergesort")
    before = len(df)
    df = df.drop_duplicates(["platform", "id"], keep="first").drop(columns="_filled")
    report.append(f"| Duplicate listings removed (same platform + id) | {before - len(df)} |")
    return df


def order_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Sorts rows, then keeps only OUTPUT_COLUMNS (plus per-category rating_* columns), in order.
    Internal helper columns such as search_rank and source_file are dropped here."""
    df = df.sort_values(["platform", "search_city", "search_rank", "id"], na_position="last",
                        kind="mergesort").reset_index(drop=True)
    extra = sorted(c for c in df.columns if c.startswith("rating_") and c not in OUTPUT_COLUMNS)
    cols = [c for c in OUTPUT_COLUMNS if c in df.columns]
    pos = cols.index("rating_label") + 1 if "rating_label" in cols else len(cols)
    cols[pos:pos] = extra
    return df[cols]


def set_types(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for c in INT_COLUMNS:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
    for c in BOOL_COLUMNS + [c for c in df if c.startswith("has_")]:
        if c in df:
            df[c] = df[c].astype("boolean")
    return df


def wrangle(paths: list[str | Path], known_cities: list[str] | None = None):
    """Cleans the given raw files. Returns (DataFrame, list of report lines)."""
    city_lookup = {city_slug(c): c for c in (known_cities or [])}
    raw = load_rows(paths)
    report = [f"## Input files ({len(paths)})", ""]
    report += [f"- `{Path(p).name}`" for p in paths]
    unmapped = unmapped_fields(raw)
    if unmapped:
        report += ["", f"> **Warning:** raw fields not mapped (ignored): {', '.join(f'`{u}`' for u in unmapped)}"]
    report += ["", "## Row counts", "", "| Step | Rows |", "|---|---|", f"| Raw rows loaded | {len(raw)} |"]

    df = pd.DataFrame([clean_row(r, city_lookup) for r in raw])
    df = drop_unusable(df, report)
    full = deduplicate(df, report)  # still has internal columns (source_file, search_rank)
    df = set_types(order_columns(full))
    report.append(f"| **Final rows** ({len(df.columns)} columns) | **{len(df)}** |")

    counts = df.groupby(["market", "platform"], dropna=False).size().unstack(fill_value=0)
    report += ["", "## Listings by market and platform", ""]
    report += md_table(["Market", *counts.columns, "Total"],
                       [[m, *[int(v) for v in r], int(r.sum())] for m, r in counts.iterrows()]
                       + [["**Total**", *[f"**{int(v)}**" for v in counts.sum()], f"**{int(counts.values.sum())}**"]])
    report += validation_report([Path(p) for p in paths], raw, full, df)
    report += quality_notes(df)
    return df, report


def run(input_dirs: list[str | Path], output_csv: str | Path, report_path: str | Path,
        known_cities: list[str] | None = None) -> pd.DataFrame:
    """Finds raw files, cleans them, and writes the processed CSV + cleaning report."""
    paths = find_raw_files(input_dirs)
    if not paths:
        raise SystemExit(f"No raw .csv/.json files found in {list(map(str, input_dirs))}")
    df, report = wrangle(paths, known_cities)
    output_csv, report_path = Path(output_csv), Path(report_path)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_csv, index=False, encoding="utf-8", lineterminator="\n")
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    header = ["# Cleaning report", "", f"Generated {stamp} by `scripts/clean.py`. "
              f"Output: `{output_csv.name}` ({len(df)} rows, {len(df.columns)} columns).", ""]
    report_path.write_text("\n".join(header + report) + "\n", encoding="utf-8")
    print("\n".join(report))
    print(f"\nWrote {output_csv} ({len(df)} rows, {len(df.columns)} columns) and {report_path}")
    return df
