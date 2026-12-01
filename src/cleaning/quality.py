"""Step 5 - Data-quality checks.

Summarises what is still missing or suspicious in the cleaned table, as Markdown. The output
goes into data/processed/cleaning_report.md; fixes are described in docs/data_quality_log.md.
"""

from __future__ import annotations

import pandas as pd

# Columns that are mostly blank because only one platform publishes the field. They are kept
# on purpose: a blank means "not published by this platform", not a cleaning error.
PLATFORM_ONLY_COLUMNS = {
    "rating_label": "Vrbo only: Airbnb shows no rating word (\"Exceptional\", \"Wonderful\")",
    "check_in_time": "Vrbo only: Airbnb house rules in this data never give a check-in time",
    "checkout_time": "Vrbo only: Airbnb house rules in this data never give a checkout time",
    "rating_*": "Airbnb only: per-category ratings (accuracy, check-in, cleanliness, communication, location, value)",
    "is_exact_location": "Airbnb only: Vrbo does not say whether coordinates are exact",
    "host_*": "Airbnb only: Vrbo does not publish host details",
    "price_original_per_night": "Both platforms: blank means the listing has no discount (`is_discounted = False`)",
}

# Columns that share a prefix with a group above but are filled for both platforms.
_NOT_IN_GROUPS = {"rating_label", "rating_out_of_5", "rating_scale"}

KEY_COLUMNS = ["bedrooms", "beds", "baths", "guests", "price_total", "price_per_night",
               "rating", "reviews_count", "city", "lat", "check_in"]


def md_table(headers: list[str], rows: list[list]) -> list[str]:
    """Rows -> Markdown table lines."""
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


def _value_table(s: pd.Series, label: str, top: int | None = None) -> list[str]:
    counts = s.astype("object").fillna("(missing)").value_counts()
    if top:
        counts = counts.head(top)
    return md_table([label, "Listings"], [[k, int(v)] for k, v in counts.items()])


def quality_notes(df: pd.DataFrame) -> list[str]:
    n = len(df)
    platforms = sorted(df["platform"].dropna().unique())
    notes = ["", "## Data-quality notes (remaining after cleaning)", "",
             "Fixes already applied are listed in `docs/data_quality_log.md`.", "",
             "### Missing values in key columns", ""]

    rows = []
    for col in KEY_COLUMNS:
        if col in df:
            miss = df[col].isna()
            if miss.any():
                by = df[miss].groupby("platform").size()
                rows.append([f"`{col}`", int(miss.sum()), f"{miss.mean():.1%}",
                             *[int(by.get(p, 0)) for p in platforms]])
    notes += md_table(["Column", "Missing", f"% of {n}", *platforms], rows) if rows else ["No missing values."]

    notes += ["", "### Mostly blank, but kept on purpose", "",
              "These columns are blank for one platform because that platform does not publish the field "
              "(or, for `price_original_per_night`, because the listing has no discount). They are kept "
              "for analyses within the platform that has them.", ""]
    rows = []
    for key, why in PLATFORM_ONLY_COLUMNS.items():
        if key.endswith("*"):  # a group of columns, e.g. every rating_<category> column
            cols = [c for c in df if c.startswith(key[:-1]) and c not in _NOT_IN_GROUPS]
        else:
            cols = [key] if key in df else []
        if not cols:
            continue
        miss = df[cols].isna().all(axis=1) if key.endswith("*") else df[cols[0]].isna()
        label = f"`{key}` ({len(cols)} columns)" if key.endswith("*") else f"`{key}`"
        by = df[miss].groupby("platform").size()
        rows.append([label, f"{miss.mean():.1%}", *[f"{by.get(p, 0) / max((df['platform'] == p).sum(), 1):.0%}"
                                                    for p in platforms], why])
    notes += md_table(["Column", f"% blank of {n}", *[f"% blank {p}" for p in platforms], "Why"], rows)

    notes += ["", "### Checks", ""]
    if "price_per_night" in df:
        p = df["price_per_night"].dropna()
        if len(p):
            q1, q3 = p.quantile([0.25, 0.75])
            hi = int((p > q3 + 3 * (q3 - q1)).sum())
            notes.append(f"- **Price per night:** min ${p.min():,.0f}, median ${p.median():,.0f}, max ${p.max():,.0f}. "
                         f"{hi} extreme high values (> Q3 + 3×IQR) are kept but worth checking.")
    if "is_exact_location" in df:
        notes.append(f"- **Approximate coordinates** (`is_exact_location = False`): "
                     f"{int((df['is_exact_location'] == False).sum())}")  # noqa: E712
    if "distance_to_center_km" in df:
        notes.append(f"- **More than 40 km from the searched city centre:** {int((df['distance_to_center_km'] > 40).sum())}")
    if "city" in df and "market" in df:
        other = int((df["city"].notna() & (df["city"] != df["market"])).sum())
        notes.append(f"- **City differs from the searched market** (suburbs, boroughs): {other}")
    if "reviews_count" in df:
        notes.append(f"- **No reviews yet:** {int((df['reviews_count'].fillna(0) == 0).sum())}")

    for col, label, top in (("price_nights", "Nights in quoted price", None),
                            ("room_type", "Room type", None), ("property_type", "Property type (top 10)", 10)):
        if col in df:
            notes += ["", f"### {label}", ""] + _value_table(df[col], f"`{col}`", top)
    return notes
