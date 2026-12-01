"""Lookup tables and the final column order used by the cleaning steps."""

LIST_SEP = " | "  # separator used when a list (amenities, house rules) is stored in one CSV cell

# Raw fields that are dropped on purpose and never read: image URLs, links, host profile text,
# free-text address parts, SEO text and blank/duplicate fields (not analysed, mostly blank,
# repeat another column, or identify people/places). Host names are dropped in host_fields().
DROP_FIELDS = {"images", "thumbnail", "url", "hostInfo", "neighborhood", "metaDescription",
               "headline", "seoTitle", "amenitiesByCategory"}

# Raw fields the cleaner reads. Anything else is listed as a warning in the cleaning report.
HANDLED_FIELDS = {
    "platform", "id", "name", "propertyType", "roomType", "spaceType",
    "locationSubtitle", "address", "coordinates", "isExactLocation",
    "overviewItems", "roomInfo", "personCapacity", "priceLabel", "originalPriceLabel",
    "avgNightlyLabel", "priceQualifier", "rating", "ratingLabel", "reviewsCount", "badges",
    "isGuestFavorite", "isSuperhost", "host", "amenities", "amenitiesCount",
    "houseRules", "categoryRatings", "description", "search_city", "search_rank", "check_in", "check_out", "nights",
    "scraped_at",
} | DROP_FIELDS

# Values the scraper writes when a field is really missing.
NULL_STRINGS = {"", "null", "none", "nan", "n/a"}

US_STATES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA",
    "colorado": "CO", "connecticut": "CT", "delaware": "DE", "district of columbia": "DC",
    "florida": "FL", "georgia": "GA", "hawaii": "HI", "idaho": "ID", "illinois": "IL",
    "indiana": "IN", "iowa": "IA", "kansas": "KS", "kentucky": "KY", "louisiana": "LA",
    "maine": "ME", "maryland": "MD", "massachusetts": "MA", "michigan": "MI", "minnesota": "MN",
    "mississippi": "MS", "missouri": "MO", "montana": "MT", "nebraska": "NE", "nevada": "NV",
    "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york": "NY",
    "north carolina": "NC", "north dakota": "ND", "ohio": "OH", "oklahoma": "OK", "oregon": "OR",
    "pennsylvania": "PA", "rhode island": "RI", "south carolina": "SC", "south dakota": "SD",
    "tennessee": "TN", "texas": "TX", "utah": "UT", "vermont": "VT", "virginia": "VA",
    "washington": "WA", "west virginia": "WV", "wisconsin": "WI", "wyoming": "WY",
}
CURRENCIES = {"$": "USD", "US$": "USD", "CA$": "CAD", "C$": "CAD", "€": "EUR", "£": "GBP"}

# Rating scale used by each platform (Vrbo rates out of 10, Airbnb out of 5).
RATING_SCALE = {"airbnb": 5, "vrbo": 10}

# Approximate city-centre coordinates (lat, lng) for distance_to_center_km.
# Add a line here when a new city is added to config.yaml; unknown cities get an empty distance.
CITY_CENTERS = {
    "boston": (42.3601, -71.0589),
    "chicago": (41.8781, -87.6298),
    "los_angeles": (34.0522, -118.2437),
    "nashville": (36.1627, -86.7816),
    "new_york": (40.7128, -74.0060),
}

# Different spellings of the same city.
CITY_ALIASES = {"New York City": "New York", "NYC": "New York"}

AMENITY_FLAGS = {
    "has_pool": r"\bpool\b(?! table)",
    "has_hot_tub": r"hot tub|jacuzzi",
    "has_wifi": r"wifi|wi-fi",
    "has_kitchen": r"\bkitchen\b",
    "has_parking": r"parking",
    "has_air_conditioning": r"air conditioning|\ba/c\b",
    "has_washer": r"\bwasher\b|washing machine",
    "has_gym": r"\bgym\b|exercise equipment",
}

# Final columns, in order. Not output on purpose (see docs/data_quality_log.md #23-#24):
# url, host_profile_url, host_info_text, neighborhood, address_line, postal_code,
# price_currency, meta_description, headline, country, seo_title, host_name,
# amenities_by_category, and search_rank / source_file / search_city (used internally for
# de-duplication, sorting and `market` only).
OUTPUT_COLUMNS = [
    "platform", "id", "name", "property_type", "room_type",
    "market", "city", "state",
    "lat", "lng", "is_exact_location", "distance_to_center_km",
    "guests", "bedrooms", "beds", "baths",
    "price_total", "price_nights", "price_per_night", "price_original_per_night",
    "is_discounted",
    "rating", "rating_scale", "rating_out_of_5", "rating_label", "reviews_count",
    "is_guest_favorite", "is_superhost",
    "host_is_verified", "host_rating_count", "host_rating_avg", "host_years_hosting",
    "host_response_rate_pct", "host_response_time",
    "amenities_count", *AMENITY_FLAGS, "amenities",
    "check_in_time", "checkout_time", "pets_allowed", "house_rules",
    "description", "check_in", "check_out", "scraped_at",
]
