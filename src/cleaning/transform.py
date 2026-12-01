"""Step 3 - Transform one raw listing into one clean row.

Airbnb and Vrbo exports use slightly different field names and formats; clean_row()
maps both onto the same set of columns (see constants.OUTPUT_COLUMNS).
"""

from __future__ import annotations

import json
import re

from .constants import AMENITY_FLAGS, CITY_ALIASES, CITY_CENTERS, LIST_SEP, RATING_SCALE
from .parse import (
    blank, city_slug, clean_description, clean_neighborhood, coalesce_bool, haversine_km,
    join_list, nights_from, norm_country, norm_state, norm_text, parse_price, parse_room_counts,
    parse_time, response_rate_pct, split_location, split_property_type, to_bool, to_float, to_int,
)


def _dict(v) -> dict:
    return v if isinstance(v, dict) else {}


def _list(v) -> list:
    if isinstance(v, list):
        return v
    return [v] if isinstance(v, str) else []


def search_city_for(r: dict, known_cities: dict[str, str]) -> str | None:
    """The city that was searched. Older exports did not store it, so fall back to the file name."""
    if not blank(r.get("search_city")):
        return norm_text(r["search_city"])
    slug = r.get("_city_slug")
    if not slug:
        return None
    return known_cities.get(slug) or slug.replace("_", " ").title()


def identity(r: dict, out: dict) -> None:
    out["platform"] = (norm_text(r.get("platform")) or r.get("_platform_hint") or "").lower() or None
    out["id"] = str(r["id"]).strip() if not blank(r.get("id")) else None
    out["url"] = norm_text(r.get("url"))
    out["name"] = norm_text(r.get("name"))
    out["headline"] = norm_text(r.get("headline"))
    ptype, extra = split_property_type(r.get("propertyType"))
    out["property_type"] = ptype
    out["room_type"] = norm_text(r.get("roomType"))
    return extra  # Vrbo's "2 bedrooms · 3 beds" pieces, used for room counts


def location(r: dict, out: dict, known_cities: dict[str, str]) -> None:
    addr, coord = _dict(r.get("address")), _dict(r.get("coordinates"))
    city, state, country = split_location(r.get("locationSubtitle"))
    city = addr.get("city") or city
    state = addr.get("province") or state
    country = addr.get("countryCode") or country
    out["search_city"] = search_city_for(r, known_cities)
    out["market"] = out["search_city"].split(",")[0].strip() if out["search_city"] else None
    city = CITY_ALIASES.get(norm_text(city), norm_text(city))
    out["city"], out["state"], out["country"] = city, norm_state(state), norm_country(country)
    out["neighborhood"] = clean_neighborhood(r.get("neighborhood"))
    out["address_line"] = norm_text(addr.get("full"))
    out["postal_code"] = norm_text(str(addr["postalCode"])) if not blank(addr.get("postalCode")) else None
    lat, lng = to_float(coord.get("lat")), to_float(coord.get("lng"))
    if lat is not None and lng is not None and not (-90 <= lat <= 90 and -180 <= lng <= 180 and (lat, lng) != (0, 0)):
        lat = lng = None  # impossible coordinates
    out["lat"], out["lng"] = lat, lng
    out["is_exact_location"] = to_bool(r.get("isExactLocation"))
    center = CITY_CENTERS.get(city_slug(out["market"]))
    out["distance_to_center_km"] = haversine_km(lat, lng, *center) if center else None


def size(r: dict, out: dict, extra_texts: list[str]) -> None:
    # Vrbo sometimes lists only the bathroom count among its amenities ("2 bathrooms"): use it last.
    amenity_counts = [a for a in _list(r.get("amenities")) if isinstance(a, str)
                      and re.fullmatch(r"\s*\d+(?:\.\d+)?\+?\s+(?:bedrooms?|bathrooms?)\s*", a, re.I)]
    texts = _list(r.get("overviewItems")) + _list(r.get("roomInfo")) + extra_texts + amenity_counts
    bedrooms, beds, baths, guests = parse_room_counts(texts)
    out["guests"] = to_int(r.get("personCapacity")) or guests
    out["bedrooms"], out["beds"], out["baths"] = bedrooms, beds, baths


def price(r: dict, out: dict) -> None:
    """Airbnb: priceLabel is the TOTAL for the stay, qualifier is 'for 5 nights'.
    Vrbo:   priceLabel is PER NIGHT, qualifier is '$570 for 3 nights' (the total)."""
    label_amt, cur = parse_price(r.get("priceLabel"))
    qual_amt, qual_cur = parse_price(r.get("priceQualifier")) if re.search(r"\d", str(r.get("priceQualifier") or "")) else (None, None)
    if qual_amt is not None and not re.search(r"[$€£]", str(r.get("priceQualifier"))):
        qual_amt = None  # e.g. "for 5 nights": the number is the night count, not money
    nights = nights_from(r.get("priceQualifier")) or to_int(r.get("nights"))
    orig_amt, _ = parse_price(r.get("originalPriceLabel"))

    if qual_amt is not None:  # Vrbo style
        total, per_night, orig_per_night = qual_amt, label_amt, orig_amt
    else:  # Airbnb style
        total = label_amt
        per_night = round(label_amt / nights, 2) if label_amt is not None and nights else None
        orig_per_night = round(orig_amt / nights, 2) if orig_amt is not None and nights else None
    if per_night is not None and per_night <= 0:
        total = per_night = None
    out["price_total"], out["price_nights"], out["price_per_night"] = total, nights, per_night
    out["price_original_per_night"] = orig_per_night
    out["is_discounted"] = (orig_per_night > per_night) if orig_per_night is not None and per_night is not None else False
    out["price_currency"] = cur or qual_cur


def ratings(r: dict, out: dict) -> None:
    reviews = to_int(r.get("reviewsCount"))
    rating = to_float(r.get("rating"))
    scale = RATING_SCALE.get(out["platform"], 10 if rating is not None and rating > 5 else 5)
    if rating is not None and not (0 <= rating <= scale):
        rating = None  # out of range for the platform's scale
    if rating == 0 and not reviews:
        rating = None  # "0" with no reviews means "not rated yet"
    out["rating"] = rating
    out["rating_scale"] = scale
    out["rating_out_of_5"] = round(rating * 5 / scale, 3) if rating is not None else None
    out["rating_label"] = norm_text(r.get("ratingLabel"))
    out["reviews_count"] = reviews
    for k, v in _dict(r.get("categoryRatings")).items():
        out[f"rating_{re.sub(r'[^a-z0-9]+', '_', str(k).lower()).strip('_')}"] = to_float(v)

    badges = [b for b in _list(r.get("badges")) if isinstance(b, str)]
    host = _dict(r.get("host"))
    out["is_guest_favorite"] = coalesce_bool(r.get("isGuestFavorite"), True if "Guest favorite" in badges else None)
    out["is_superhost"] = coalesce_bool(r.get("isSuperhost"), host.get("isSuperhost"),
                                        True if "Superhost" in badges else None)


def host_fields(r: dict, out: dict) -> None:
    host = _dict(r.get("host"))
    out["host_name"] = norm_text(host.get("name"))
    out["host_is_verified"] = to_bool(host.get("isVerified"))
    out["host_rating_count"] = to_int(host.get("ratingCount"))
    out["host_rating_avg"] = to_float(host.get("ratingAverage"))
    out["host_years_hosting"] = to_int(host.get("yearsHosting"))
    out["host_response_rate_pct"] = response_rate_pct(host.get("responseRate"))
    out["host_response_time"] = norm_text(host.get("responseTime"))
    out["host_profile_url"] = norm_text(host.get("profileUrl"))
    out["host_info_text"] = clean_description(r.get("hostInfo"))


def amenities(r: dict, out: dict) -> None:
    items = [norm_text(a) for a in _list(r.get("amenities")) if isinstance(a, str) and not blank(a)]
    items = list(dict.fromkeys(a for a in items if a))  # drop duplicates, keep order
    out["amenities_count"] = len(items) if items else None
    blob = " ; ".join(items).lower()
    for col, pattern in AMENITY_FLAGS.items():
        out[col] = bool(re.search(pattern, blob)) if items else None
    out["amenities"] = LIST_SEP.join(items) if items else None
    abc = r.get("amenitiesByCategory")
    out["amenities_by_category"] = json.dumps(abc, ensure_ascii=False, sort_keys=True) if isinstance(abc, dict) and abc else None


def rules(r: dict, out: dict) -> None:
    raw = r.get("houseRules")
    if isinstance(raw, str):  # Vrbo: one text blob with line breaks
        rule_list = [norm_text(x) for x in raw.split("\n")]
    else:
        rule_list = [norm_text(x) for x in _list(raw) if isinstance(x, str)]
    rule_list = [x for x in rule_list if x]
    ci = next((x for x in rule_list if re.search(r"check-?\s?in", x, re.I)), None)
    co = next((x for x in rule_list if re.search(r"check-?\s?out", x, re.I)), None)
    out["check_in_time"], out["checkout_time"] = parse_time(ci), parse_time(co)
    low = " ; ".join(rule_list).lower()
    out["pets_allowed"] = (False if re.search(r"no pets|pets not allowed", low)
                           else True if re.search(r"pets allowed|pets welcome|pets are allowed", low) else None)
    out["house_rules"] = LIST_SEP.join(rule_list) if rule_list else None


def text_and_provenance(r: dict, out: dict) -> None:
    out["description"] = clean_description(r.get("description"))
    out["seo_title"] = norm_text(r.get("seoTitle"))
    out["meta_description"] = norm_text(r.get("metaDescription"))
    out["search_rank"] = to_int(r.get("search_rank"))
    out["check_in"] = norm_text(r.get("check_in"))
    out["check_out"] = norm_text(r.get("check_out"))
    out["scraped_at"] = norm_text(r.get("scraped_at")) or r.get("_file_ts")
    out["source_file"] = r.get("_source_file")


def clean_row(r: dict, known_cities: dict[str, str] | None = None) -> dict:
    known_cities = known_cities or {}
    out: dict = {}
    extra_texts = identity(r, out)
    location(r, out, known_cities)
    size(r, out, extra_texts)
    price(r, out)
    ratings(r, out)
    host_fields(r, out)
    amenities(r, out)
    rules(r, out)
    text_and_provenance(r, out)
    return out
