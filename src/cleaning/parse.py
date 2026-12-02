"""Step 2 - Value parsers.

Small, pure functions that turn one messy raw value (a price label, a room-count
sentence, a location string...) into a clean typed value. Used by transform.py.
"""

from __future__ import annotations

import html
import math
import re
from datetime import datetime

from .constants import CURRENCIES, LIST_SEP, NULL_STRINGS, US_STATES


def blank(v) -> bool:
    if v is None or v == [] or v == {}:
        return True
    if isinstance(v, float) and v != v:  # NaN
        return True
    return isinstance(v, str) and v.strip().lower() in NULL_STRINGS


def norm_text(s):
    """Unescapes HTML entities, replaces non-breaking spaces, collapses repeated spaces."""
    if not isinstance(s, str):
        return s
    s = s.replace(" ", " ").replace("\xa0", " ")
    s = html.unescape(s)
    s = re.sub(r"[ \t]+", " ", s).strip()
    return None if blank(s) else s


def to_float(v):
    if blank(v) or isinstance(v, bool):
        return None
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        m = re.search(r"\d[\d,]*\.?\d*", str(v))
        return float(m.group(0).replace(",", "")) if m else None


def to_int(v):
    f = to_float(v)
    return int(f) if f is not None else None


def to_bool(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, str) and v.strip().lower() in ("true", "false"):
        return v.strip().lower() == "true"
    return None


def parse_price(label):
    """'$1,392' -> (1392.0, 'USD'). Returns (None, None) when nothing numeric."""
    if blank(label):
        return None, None
    label = norm_text(str(label)) or ""
    m = re.search(r"(CA\$|C\$|US\$|\$|€|£)\s*([\d,]+(?:\.\d+)?)", label)
    if m:
        return float(m.group(2).replace(",", "")), CURRENCIES.get(m.group(1))
    return to_float(label), None


def nights_from(qualifier):
    """'for 5 nights' -> 5, '$570 for 3 nights' -> 3, 'per night' -> 1."""
    if blank(qualifier):
        return None
    m = re.search(r"(\d+)\s*nights?", str(qualifier), re.I)
    if m:
        return int(m.group(1))
    if re.search(r"night", str(qualifier), re.I):
        return 1
    return None


def coalesce_bool(*vals):
    vals = [b for b in (to_bool(v) for v in vals) if b is not None]
    return any(vals) if vals else None


def parse_time(text):
    """'Check-in after 4:00 PM' -> '16:00'."""
    m = re.search(r"(\d{1,2})(?::(\d{2}))?\s*([AP]M)", text or "", re.I)
    if not m:
        return None
    return datetime.strptime(f"{m.group(1)}:{m.group(2) or '00'} {m.group(3).upper()}", "%I:%M %p").strftime("%H:%M")


def parse_room_counts(texts: list[str]):
    """Pulls bedrooms / beds / baths / guests out of free-text items like
    '2 bedrooms', '3 beds', '1.5 shared baths', '2+ bathrooms', 'Sleeps 6', 'Studio'."""
    cleaned = [norm_text(t) for t in texts if isinstance(t, str)]
    pool = " ; ".join(t.lower() for t in cleaned if t)
    bedrooms = beds = baths = guests = None
    m = re.search(r"(\d+(?:\.\d+)?)\+?\s+bedrooms?\b", pool)
    if m:
        bedrooms = float(m.group(1))
    elif "studio" in pool:
        bedrooms = 0.0
    m = re.search(r"\b(\d+)\+?\s+(?:[a-z-]+\s+){0,2}beds?\b", pool)  # '3 beds', '2 queen beds', '1 double sofa bed'
    if m:
        beds = float(m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\+?\s+(?:shared\s+|private\s+)?bath(?:room)?s?\b", pool)
    if m:
        baths = float(m.group(1))
    elif re.search(r"half-bath", pool):
        baths = 0.5
    m = re.search(r"(\d+)\+?\s+guests?\b", pool) or re.search(r"sleeps\s+(\d+)", pool)
    if m:
        guests = int(m.group(1))
    return bedrooms, beds, baths, guests


def split_property_type(s):
    """Vrbo packs counts into the type: 'Apartment · 2 bedrooms · 3 beds' -> ('Apartment', ['2 bedrooms', '3 beds'])."""
    s = norm_text(s)
    if not s:
        return None, []
    parts = [p.strip() for p in s.split("·") if p.strip()]
    return (parts[0] if parts else None), parts[1:]


def split_location(subtitle):
    """'Nashville, Tennessee, United States' -> (city, state, country)."""
    if blank(subtitle):
        return None, None, None
    parts = [p.strip() for p in str(subtitle).split(",")]
    if len(parts) >= 3:
        return parts[-3], parts[-2], parts[-1]
    if len(parts) == 2:
        return parts[0], None, parts[1]
    return parts[0], None, None


def norm_state(s):
    if blank(s):
        return None
    s = str(s).strip()
    return US_STATES.get(s.lower(), s.upper() if len(s) == 2 else s)


# Personal contact details hosts sometimes write into free text. Phone numbers must not be
# preceded by a letter or dash, so short-term-rental permit numbers ("STR-005300-2024") are kept.
_PHONE = r"(?<![\w-])(?:\+?1[-. ]?)?\(?\d{3}\)?[-. ]?\d{3}[-. ]\d{4}(?![\w-])"
_EMAIL = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
_PROFILE_LINK = r"(?:https?://)?(?:www\.)?airbnb\.[a-z.]+/users/show/\d+"
REDACTED = "[removed]"


def redact_contacts(s):
    """Replaces phone numbers, email addresses and host-profile links with '[removed]'."""
    if not isinstance(s, str):
        return s
    for pattern in (_PROFILE_LINK, _EMAIL, _PHONE):
        s = re.sub(pattern, REDACTED, s, flags=re.I)
    return s


def clean_description(s):
    """Strips HTML tags, keeping paragraph breaks."""
    if not isinstance(s, str):
        return None
    s = re.sub(r"<\s*br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = norm_text(s)
    if not s:
        return None
    s = re.sub(r"\n\s*\n+", "\n\n", s)
    return s or None


def join_list(v):
    if isinstance(v, list):
        items = [norm_text(str(x)) for x in v if not blank(x)]
        items = [x for x in items if x]
        return LIST_SEP.join(items) if items else None
    return norm_text(v) if not blank(v) else None


def response_rate_pct(v):
    """'100%' -> 100.0"""
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", str(v or ""))
    return float(m.group(1)) if m else None


def haversine_km(lat1, lng1, lat2, lng2):
    if None in (lat1, lng1, lat2, lng2):
        return None
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(6371 * 2 * math.asin(math.sqrt(a)), 2)


def city_slug(city) -> str | None:
    """'New York, NY' -> 'new_york' (same rule as src.config.city_slug)."""
    if blank(city):
        return None
    return re.sub(r"[^a-z0-9]+", "_", str(city).split(",")[0].lower()).strip("_") or None
