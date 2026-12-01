"""Step 6 - Integration & validation.

Evidence that the cleaned table is correct, written into the cleaning report on every run:
row counts per input file, key uniqueness, allowed-range checks, required columns that must
never be blank, spot checks of random listings against their raw rows, and how the sources
were combined (including listings that look like the same property on both platforms).
"""

from __future__ import annotations

import difflib
import math
import re
from collections import Counter
from pathlib import Path

import pandas as pd

from .constants import AMENITY_FLAGS, LIST_SEP
from .quality import md_table

SPOT_CHECKS_PER_PLATFORM = 5
SPOT_CHECK_SEED = 304  # fixed, so every run checks the same listings

# Columns that must be filled in every row for the dataset to be usable.
REQUIRED_COLUMNS = ["platform", "id", "name", "property_type", "market", "city", "state",
                    "lat", "lng", "price_total", "price_nights", "price_per_night", "amenities"]

# Cross-platform overlap: a Vrbo and an Airbnb listing this close, with names this similar,
# are probably the same property. Airbnb blurs coordinates by up to ~0.5 km on purpose.
# Bedroom counts may differ by 1 (Vrbo often lists a studio as "1 bedroom"); a bigger gap
# means two different units in the same building.
OVERLAP_MAX_KM = 0.5
OVERLAP_MIN_NAME_SIMILARITY = 0.85
OVERLAP_MAX_BEDROOM_GAP = 1

_TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def _rating_categories(df: pd.DataFrame) -> list[str]:
    return [c for c in df if c.startswith("rating_") and c not in ("rating_label", "rating_out_of_5", "rating_scale")]


def _range_rules(df: pd.DataFrame) -> list[tuple[str, str, pd.Series, pd.Series]]:
    """(severity, rule, rows the rule applies to, rows that break it).
    FAIL = impossible value (a cleaning bug). WARN = possible but unusual, worth a look."""
    n = lambda c: pd.to_numeric(df[c], errors="coerce")  # noqa: E731
    has = lambda c: df[c].notna()  # noqa: E731
    cats = _rating_categories(df)
    cat_vals = df[cats].apply(pd.to_numeric, errors="coerce") if cats else pd.DataFrame(index=df.index)
    amen_len = df["amenities"].fillna("").map(lambda s: len(s.split(LIST_SEP)) if s else 0)
    std = df["amenities_std"].fillna("").map(lambda s: set(s.split(LIST_SEP)) if s else set())
    flag_mismatch = pd.Series(False, index=df.index)
    for col, name in AMENITY_FLAGS.items():
        flag_mismatch |= df[col].notna() & (df[col].astype("boolean") != std.map(lambda s, n=name: n in s))
    expected_total = n("price_per_night") * n("price_nights")
    both_prices = has("price_original_per_night") & has("price_per_night")
    return [
        ("FAIL", "`rating` between 0 and the platform's scale (5 Airbnb, 10 Vrbo)",
         has("rating"), (n("rating") < 0) | (n("rating") > n("rating_scale"))),
        ("FAIL", "`rating_out_of_5` between 0 and 5", has("rating_out_of_5"),
         (n("rating_out_of_5") < 0) | (n("rating_out_of_5") > 5)),
        ("FAIL", f"Category ratings (`rating_<category>`, {len(cats)} columns) between 0 and 5",
         cat_vals.notna().any(axis=1), ((cat_vals < 0) | (cat_vals > 5)).any(axis=1)),
        ("FAIL", "`price_per_night` > 0", has("price_per_night"), n("price_per_night") <= 0),
        ("FAIL", "`price_total` > 0", has("price_total"), n("price_total") <= 0),
        ("FAIL", "`price_nights` between 1 and 30", has("price_nights"),
         (n("price_nights") < 1) | (n("price_nights") > 30)),
        ("FAIL", "`price_total` = `price_per_night` × `price_nights` (within 1%)",
         has("price_total") & expected_total.notna(),
         (n("price_total") - expected_total).abs() > 0.01 * expected_total),
        ("FAIL", "`price_original_per_night` ≥ `price_per_night` (a discount never raises the price)",
         both_prices, n("price_original_per_night") < n("price_per_night")),
        ("FAIL", "`is_discounted` is True exactly when the original price is higher", has("is_discounted"),
         df["is_discounted"].fillna(False).astype(bool)
         != (both_prices & (n("price_original_per_night") > n("price_per_night")))),
        ("FAIL", "`lat` between -90 and 90, `lng` between -180 and 180, not (0, 0)", has("lat") & has("lng"),
         (n("lat").abs() > 90) | (n("lng").abs() > 180) | ((n("lat") == 0) & (n("lng") == 0))),
        ("FAIL", "`bedrooms`, `beds`, `baths` ≥ 0 and `guests` ≥ 1",
         has("bedrooms") | has("beds") | has("baths") | has("guests"),
         (n("bedrooms") < 0) | (n("beds") < 0) | (n("baths") < 0) | (n("guests") < 1)),
        ("FAIL", "`reviews_count` ≥ 0", has("reviews_count"), n("reviews_count") < 0),
        ("FAIL", "`host_response_rate_pct` between 0 and 100", has("host_response_rate_pct"),
         (n("host_response_rate_pct") < 0) | (n("host_response_rate_pct") > 100)),
        ("FAIL", "`host_rating_avg` between 0 and 5", has("host_rating_avg"),
         (n("host_rating_avg") < 0) | (n("host_rating_avg") > 5)),
        ("FAIL", "`amenities_count` equals the number of items in `amenities`", has("amenities_count"),
         n("amenities_count") != amen_len),
        ("FAIL", "Each `has_*` flag is True exactly when its standard name is in `amenities_std`",
         has("amenities"), flag_mismatch),
        ("FAIL", "`check_in_time` / `checkout_time` are valid 24-hour times (HH:MM)",
         has("check_in_time") | has("checkout_time"),
         df["check_in_time"].dropna().map(lambda t: not _TIME.match(str(t))).reindex(df.index, fill_value=False)
         | df["checkout_time"].dropna().map(lambda t: not _TIME.match(str(t))).reindex(df.index, fill_value=False)),
        ("WARN", "`bedrooms` ≤ 10, `baths` ≤ 10, `beds` ≤ 30, `guests` ≤ 30",
         has("bedrooms") | has("beds") | has("baths") | has("guests"),
         (n("bedrooms") > 10) | (n("baths") > 10) | (n("beds") > 30) | (n("guests") > 30)),
        ("WARN", "`price_per_night` ≤ $5,000", has("price_per_night"), n("price_per_night") > 5000),
        ("WARN", "`distance_to_center_km` ≤ 40 (listing is in or near the searched city)",
         has("distance_to_center_km"), n("distance_to_center_km") > 40),
        ("WARN", "A `rating` comes with at least one review", has("rating"), n("reviews_count").fillna(0) == 0),
        ("WARN", "`host_years_hosting` ≤ 18 (Airbnb launched in 2008)", has("host_years_hosting"),
         n("host_years_hosting") > 18),
    ]


def _status(severity: str, broken: int) -> str:
    return "PASS" if broken == 0 else f"**{severity}**"


def file_counts(paths: list[Path], raw: list[dict], full: pd.DataFrame) -> list[str]:
    raw_by_file = Counter(r["_source_file"] for r in raw)
    fields_by_file: dict[str, set] = {}
    for r in raw:
        fields_by_file.setdefault(r["_source_file"], set()).update(k for k in r if not k.startswith("_"))
    kept = full["source_file"].value_counts()
    rows = [[f"`{Path(p).name}`", len(fields_by_file.get(Path(p).name, ())), raw_by_file.get(Path(p).name, 0),
             int(kept.get(Path(p).name, 0)), raw_by_file.get(Path(p).name, 0) - int(kept.get(Path(p).name, 0))]
            for p in paths]
    all_fields = set().union(*fields_by_file.values()) if fields_by_file else set()
    rows.append(["**Total**", f"**{len(all_fields)}** distinct", f"**{len(raw)}**", f"**{len(full)}**",
                 f"**{len(raw) - len(full)}**"])
    return md_table(["Input file", "Raw fields", "Raw rows", "Rows in final table", "Rows removed"], rows)


def key_checks(df: pd.DataFrame) -> list[str]:
    dup = int(df.duplicated(["platform", "id"]).sum())
    blank_key = int((df["platform"].isna() | df["id"].isna()).sum())
    id_ok = int(df["id"].astype(str).str.fullmatch(r"\d+").sum())
    rows = [
        ["`(platform, id)` is unique", f"{len(df)} rows, {df[['platform', 'id']].drop_duplicates().shape[0]} distinct keys",
         "PASS" if dup == 0 else f"**FAIL** ({dup} repeats)"],
        ["`platform` and `id` are never blank", f"{blank_key} blank", "PASS" if blank_key == 0 else "**FAIL**"],
        ["`id` is stored as exact digits (not rounded into a float like `1.2e18`)",
         f"{id_ok} of {len(df)} rows", "PASS" if id_ok == len(df) else "**FAIL**"],
        ["`platform` is only `airbnb` or `vrbo`", ", ".join(sorted(df["platform"].dropna().unique())),
         "PASS" if set(df["platform"].dropna()) <= {"airbnb", "vrbo"} else "**FAIL**"],
    ]
    return md_table(["Check", "Result", "Status"], rows)


def range_checks(df: pd.DataFrame) -> list[str]:
    rows = []
    for severity, rule, applies, broken in _range_rules(df):
        k = int((applies & broken.fillna(False).astype(bool)).sum())
        rows.append([rule, int(applies.sum()), k, _status(severity, k)])
    return md_table(["Rule", "Rows checked", "Rows breaking it", "Status"], rows)


def required_checks(df: pd.DataFrame) -> list[str]:
    rows = []
    for c in REQUIRED_COLUMNS:
        if c in df:
            k = int(df[c].isna().sum())
            rows.append([f"`{c}`", k, "PASS" if k == 0 else "**FAIL**"])
    return md_table(["Required column", "Blank rows", "Status"], rows)


# --- Spot checks: re-read the raw value with simple, independent parsing -------------------

def _num(text) -> float | None:
    """First number in a raw value ('$1,392 total' -> 1392.0)."""
    if text is None or (isinstance(text, float) and math.isnan(text)):
        return None
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(text))
    return float(m.group().replace(",", "")) if m else None


def _raw_bedrooms(r: dict) -> float | None:
    def strings(v):
        if isinstance(v, str):
            yield v
        elif isinstance(v, list):
            for x in v:
                yield from strings(x)
        elif isinstance(v, dict):
            for x in v.values():
                yield from strings(x)
    text = " ; ".join(s for k in ("overviewItems", "roomInfo", "propertyType") for s in strings(r.get(k)))
    m = re.search(r"(\d+)\s*bedrooms?\b", text, re.I)
    if m:
        return float(m.group(1))
    return 0.0 if re.search(r"\bstudio\b", text, re.I) else None


def _same(a, b) -> bool:
    a = None if a is None or (isinstance(a, float) and math.isnan(a)) or a is pd.NA else float(a)
    b = None if b is None or (isinstance(b, float) and math.isnan(b)) or b is pd.NA else float(b)
    return (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 0.01)


def _fmt(v) -> str:
    if v is None or v is pd.NA or (isinstance(v, float) and math.isnan(v)):
        return "–"
    v = float(v)
    return f"{v:,.0f}" if v.is_integer() else f"{v:,.2f}"


def spot_checks(df: pd.DataFrame, raw: list[dict]) -> tuple[list[str], int, int]:
    by_key = {}
    for r in raw:
        platform = (str(r.get("platform") or r.get("_platform_hint") or "")).strip().lower()
        by_key[(platform, str(r.get("id", "")).strip())] = r
    sample = pd.concat([g.sample(min(SPOT_CHECKS_PER_PLATFORM, len(g)), random_state=SPOT_CHECK_SEED)
                        for _, g in df.groupby("platform")])
    rows, matched = [], 0
    for _, c in sample.iterrows():
        r = by_key.get((c["platform"], str(c["id"])), {})
        raw_price = _num(r.get("priceLabel"))
        clean_price = c["price_total"] if c["platform"] == "airbnb" else c["price_per_night"]
        raw_rating, raw_reviews = _num(r.get("rating")), _num(r.get("reviewsCount"))
        if raw_rating == 0 and not raw_reviews:
            raw_rating = None  # "0 with no reviews" means not rated yet (data-quality log #7)
        raw_bed = _raw_bedrooms(r)
        checks = [(raw_price, clean_price), (raw_rating, c["rating"]), (raw_reviews, c["reviews_count"])]
        if raw_bed is not None:  # only compare when the raw text states it
            checks.append((raw_bed, c["bedrooms"]))
        ok = bool(r) and all(_same(a, b) for a, b in checks)
        matched += ok
        price_label = "total" if c["platform"] == "airbnb" else "per night"
        rows.append([c["platform"], f"`{c['id']}`", str(c["name"])[:40].replace("|", "/"),
                     f"{_fmt(raw_price)} → {_fmt(clean_price)} ({price_label})",
                     f"{_fmt(raw_rating)} → {_fmt(c['rating'])}",
                     f"{_fmt(raw_reviews)} → {_fmt(c['reviews_count'])}",
                     f"{_fmt(raw_bed) if raw_bed is not None else 'not stated'} → {_fmt(c['bedrooms'])}",
                     "PASS" if ok else "**FAIL**"])
    table = md_table(["Platform", "id", "Name", "Price raw → clean", "Rating raw → clean",
                      "Reviews raw → clean", "Bedrooms raw → clean", "Match"], rows)
    return table, matched, len(rows)


# --- Integration: how sources were combined, and possible cross-platform overlap -----------

def _km(lat1, lng1, lat2, lng2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(a))


def cross_platform_overlap(df: pd.DataFrame) -> pd.DataFrame:
    """Vrbo/Airbnb pairs within OVERLAP_MAX_KM whose names are at least OVERLAP_MIN_NAME_SIMILARITY alike."""
    a = df[(df["platform"] == "airbnb") & df["lat"].notna()]
    v = df[(df["platform"] == "vrbo") & df["lat"].notna()]
    pairs = []
    for _, x in v.iterrows():
        near = a[((a["lat"] - x["lat"]).abs() < 0.01) & ((a["lng"] - x["lng"]).abs() < 0.01)]
        for _, y in near.iterrows():
            km = _km(x["lat"], x["lng"], y["lat"], y["lng"])
            sim = difflib.SequenceMatcher(None, str(x["name"]).lower(), str(y["name"]).lower()).ratio()
            bed_gap = abs(x["bedrooms"] - y["bedrooms"]) if pd.notna(x["bedrooms"]) and pd.notna(y["bedrooms"]) else 0
            if km <= OVERLAP_MAX_KM and sim >= OVERLAP_MIN_NAME_SIMILARITY and bed_gap <= OVERLAP_MAX_BEDROOM_GAP:
                pairs.append({"market": x["market"], "vrbo_id": x["id"], "airbnb_id": y["id"],
                              "name": x["name"], "km": round(km, 2), "name_similarity": round(sim, 2),
                              "vrbo_bedrooms": x["bedrooms"], "airbnb_bedrooms": y["bedrooms"],
                              "vrbo_price": x["price_per_night"], "airbnb_price": y["price_per_night"]})
    return pd.DataFrame(pairs)


def integration_notes(df: pd.DataFrame, n_files: int) -> list[str]:
    lines = [f"The {n_files} raw files are **stacked (appended), not joined**: each row is one listing from "
             "one platform, so there is no join key and no match rate between sources. Both platforms are "
             "mapped onto the same columns (`transform.py`) and identified by `(platform, id)`.", "",
             f"**Possible same property on both platforms.** A Vrbo and an Airbnb listing are flagged when they "
             f"are within {OVERLAP_MAX_KM} km of each other and their names are at least "
             f"{OVERLAP_MIN_NAME_SIMILARITY:.0%} similar, and their bedroom counts differ by at most "
             f"{OVERLAP_MAX_BEDROOM_GAP} (Vrbo often lists a studio as 1 bedroom). These rows are **kept**: each is a real, separate listing "
             "with its own price and reviews, but cross-platform comparisons may count the property twice.", ""]
    pairs = cross_platform_overlap(df)
    n_vrbo = int((df["platform"] == "vrbo").sum())
    if pairs.empty:
        return lines + ["No likely cross-listed properties found."]
    lines.append(f"- Likely cross-listed pairs: **{len(pairs)}** "
                 f"({pairs['vrbo_id'].nunique()} of {n_vrbo} Vrbo listings, "
                 f"{pairs['vrbo_id'].nunique() / max(n_vrbo, 1):.1%})")
    by_market = pairs.groupby("market").size()
    lines.append("- By market: " + ", ".join(f"{m} {int(k)}" for m, k in by_market.items()))
    lines.append("- The nightly prices below were quoted for different stay dates and lengths on each platform, "
                 "so they are shown for reference only and are not a like-for-like price comparison.")
    lines += ["", *md_table(["Market", "Vrbo id", "Airbnb id", "Name", "Distance (km)", "Name similarity",
                             "Bedrooms (Vrbo / Airbnb)", "Vrbo $/night", "Airbnb $/night"],
                            [[p.market, f"`{p.vrbo_id}`", f"`{p.airbnb_id}`", str(p.name)[:40].replace("|", "/"),
                              p.km, p.name_similarity, f"{_fmt(p.vrbo_bedrooms)} / {_fmt(p.airbnb_bedrooms)}",
                              _fmt(p.vrbo_price), _fmt(p.airbnb_price)]
                             for p in pairs.sort_values(["market", "name"]).itertuples()])]
    return lines


def validation_report(paths: list[Path], raw: list[dict], full: pd.DataFrame, final: pd.DataFrame) -> list[str]:
    """full = de-duplicated rows with internal columns (source_file); final = the output table."""
    spot_table, matched, checked = spot_checks(final, raw)
    out = ["", "## Integration & validation", "",
           "### Row counts per input file", "",
           f"Raw fields are the distinct fields in each export; they are mapped onto **{len(final.columns)} "
           "output columns**.", "",
           *file_counts(paths, raw, full),
           "", "### Key uniqueness", "", *key_checks(final),
           "", "### Allowed ranges", "",
           "**FAIL** means an impossible value (a cleaning bug). **WARN** means a possible but unusual value that "
           "is kept and worth a look.", "", *range_checks(final),
           "", "### Required columns (must never be blank)", "", *required_checks(final),
           "", "### Spot checks against the raw files", "",
           f"{checked} listings ({SPOT_CHECKS_PER_PLATFORM} per platform, random seed {SPOT_CHECK_SEED}) are looked "
           "up in their raw file by `(platform, id)`. The raw value is re-read with simple, separate parsing and "
           "compared with the cleaned value. Airbnb's raw price is the stay total; Vrbo's is per night. Bedrooms are "
           "compared only when the raw text states them. "
           f"**{matched} of {checked} match.**", "", *spot_table,
           "", "### How the sources were combined", "", *integration_notes(final, len(paths))]
    return out
