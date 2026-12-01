"""Step 5 - Data-quality checks.

Summarises what is still missing or suspicious in the cleaned table, as Markdown. The output
goes into data/processed/cleaning_report.md; fixes are described in docs/data_quality_log.md.
"""

from __future__ import annotations

import pandas as pd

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

    for col, label, top in (("price_nights", "Nights in quoted price", None), ("price_currency", "Currency", None),
                            ("room_type", "Room type", None), ("property_type", "Property type (top 10)", 10)):
        if col in df:
            notes += ["", f"### {label}", ""] + _value_table(df[col], f"`{col}`", top)
    return notes
