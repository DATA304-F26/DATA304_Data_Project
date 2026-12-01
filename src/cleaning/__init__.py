"""Cleaning pipeline for the Airbnb / Vrbo raw exports.

Modules, in the order the data flows through them:
    load.py       read raw JSON / CSV files into nested dicts
    parse.py      value-level parsers (prices, room counts, locations, text)
    transform.py  map one raw listing onto the clean column set
    amenity_match.py  match raw amenity text to the common amenity list (fuzzy + spaCy)
    pipeline.py   combine, drop bad rows, de-duplicate, order + type columns, write files
    quality.py    data-quality summary for the cleaning report
    validate.py   integration & validation checks (counts, keys, ranges, spot checks, overlap)
    constants.py  lookup tables and the output column list
"""

from .pipeline import run, wrangle

__all__ = ["run", "wrangle"]
