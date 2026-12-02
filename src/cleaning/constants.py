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
# A line is added here when a new city is added to config.yaml; unknown cities get an empty distance.
CITY_CENTERS = {
    "boston": (42.3601, -71.0589),
    "chicago": (41.8781, -87.6298),
    "los_angeles": (34.0522, -118.2437),
    "nashville": (36.1627, -86.7816),
    "new_york": (40.7128, -74.0060),
}

# Different spellings of the same city.
CITY_ALIASES = {"New York City": "New York", "NYC": "New York"}

# Common amenity list, built from the 1,725 distinct amenity strings in data/raw/ (Airbnb
# and Vrbo word the same amenity differently). Each standard name maps to the phrasings
# seen in the raw data, after amenity_match.simplify() has lowercased them and removed
# brand names / sizes / "free" / "paid" / details after a dash or colon. These aliases
# are what the fuzzy matcher compares against (step 1 and 2 in amenity_match.py).
AMENITY_ALIASES = {
    # Internet and work
    "wifi": ["wifi", "wi-fi", "wireless internet", "internet", "internet access", "fast wifi",
             "pocket wifi"],
    "ethernet": ["ethernet connection", "ethernet"],
    "dedicated workspace": ["dedicated workspace", "desk", "desk chair", "office",
                            "computer monitor", "printer"],
    # Heating and cooling
    "air conditioning": ["air conditioning", "central air conditioning", "ac", "a/c",
                         "window ac unit", "portable air conditioning", "air conditioner"],
    "heating": ["heating", "central heating", "radiant heating", "portable heater", "heater"],
    "fan": ["ceiling fan", "portable fans", "fan"],
    "fireplace": ["indoor fireplace", "fireplace"],
    # Kitchen
    "kitchen": ["kitchen", "full kitchen", "in-room kitchen", "kitchen island"],
    "kitchenette": ["kitchenette", "in-room kitchenette"],
    "refrigerator": ["refrigerator", "fridge", "in-room refrigerator"],
    "mini fridge": ["mini fridge"],
    "freezer": ["freezer"],
    "microwave": ["microwave", "in-room microwave"],
    "oven": ["oven", "single oven", "double oven", "stainless steel oven"],
    "stove": ["stove", "stovetop", "gas stove", "electric stove", "induction stove",
              "hot plate"],
    "dishwasher": ["dishwasher"],
    "coffee maker": ["coffee maker", "coffee/tea maker", "espresso machine", "french press",
                     "keurig coffee machine", "nespresso"],
    "coffee": ["coffee"],
    "kettle": ["hot water kettle", "electric kettle", "kettle"],
    "toaster": ["toaster"],
    "blender": ["blender"],
    "rice maker": ["rice maker"],
    "ice maker": ["ice maker"],
    "trash compactor": ["trash compactor"],
    "cooking basics": ["cooking basics", "spices", "baking sheet"],
    "dishes and silverware": ["dishes and silverware", "cookware, dishware, and utensils",
                              "wine glasses", "children's dinnerware"],
    "dining table": ["dining table", "separate dining area"],
    # Laundry
    "washer": ["washer", "washing machine", "laundry facilities", "laundry"],
    "dryer": ["dryer", "clothes dryer"],
    "iron": ["iron", "iron/ironing board", "ironing board"],
    "drying rack": ["drying rack for clothing", "drying rack"],
    "hangers": ["hangers"],
    "clothing storage": ["clothing storage", "closet", "dresser", "wardrobe", "walk-in closet"],
    # Bathroom and bedroom
    "hair dryer": ["hair dryer"],
    "shampoo": ["shampoo"],
    "conditioner": ["conditioner"],
    "body soap": ["body soap", "shower gel", "soap"],
    "hot water": ["hot water"],
    "shower": ["shower"],
    "bathtub": ["bathtub", "jetted bathtub", "bathtub or shower", "shower/bathtub combination"],
    "bidet": ["bidet"],
    "essentials": ["essentials", "toilet paper", "paper towels"],
    "towels": ["towels provided", "towels", "change of towels on request"],
    "bed linens": ["bed linens", "bed sheets provided", "bed sheets changed on request",
                   "change of bedsheets"],
    "extra pillows and blankets": ["extra pillows and blankets"],
    "room-darkening shades": ["room-darkening shades", "blackout shades", "blackout curtains"],
    # Safety
    "smoke alarm": ["smoke alarm", "smoke detector"],
    "carbon monoxide alarm": ["carbon monoxide alarm", "carbon monoxide detector"],
    "fire extinguisher": ["fire extinguisher"],
    "first aid kit": ["first aid kit"],
    "security cameras": ["exterior security cameras on property", "security cameras"],
    "noise monitor": ["noise decibel monitors on property", "noise monitor"],
    "safe": ["safe"],
    "deadbolt lock": ["deadbolt lock", "lock on bedroom door"],
    # Entertainment
    "tv": ["tv", "hdtv", "smart tv", "television", "tv with standard cable"],
    "sound system": ["sound system", "bluetooth sound system", "stereo", "record player"],
    "game console": ["game console", "video games"],
    "games": ["board games", "games", "children's games", "life size games", "arcade games",
              "arcade/game room"],
    "books": ["books and reading material", "books"],
    "pool table": ["pool table", "billiards/pool table", "billiards"],
    "ping pong table": ["ping pong table", "table tennis"],
    "piano": ["piano"],
    # Outdoor
    "pool": ["pool", "outdoor pool", "private pool", "shared pool", "shared outdoor pool",
             "communal pool", "heated pool", "swimming pool", "indoor pool"],
    "hot tub": ["hot tub", "jacuzzi", "private hot tub", "shared hot tub"],
    "sauna": ["sauna", "private sauna", "shared sauna"],
    "bbq grill": ["bbq grill", "barbecue grill", "shared bbq grill", "private bbq grill",
                  "barbecue utensils"],
    "patio or balcony": ["patio or balcony", "private patio or balcony",
                         "shared patio or balcony", "patio", "balcony", "porch/lanai"],
    "backyard": ["backyard", "private backyard", "shared backyard", "fenced yard", "garden"],
    "outdoor furniture": ["outdoor furniture", "sun loungers", "hammock", "beach loungers"],
    "outdoor dining area": ["outdoor dining area"],
    "fire pit": ["fire pit", "firepit"],
    "outdoor shower": ["outdoor shower"],
    "outdoor kitchen": ["outdoor kitchen", "shared outdoor kitchen", "private outdoor kitchen"],
    "bikes": ["bikes", "bicycles", "children's bikes"],
    "beach access": ["beach access", "shared beach access", "lake access", "beachfront"],
    # Parking and getting in
    "parking": ["parking", "free parking on premises", "free street parking", "street parking",
                "parking on site", "paid parking off premises", "paid parking on premises",
                "parking garage", "residential garage", "driveway parking", "parking lot",
                "garage", "onsite parking options include a garage"],
    "ev charger": ["ev charger", "electric car charging station"],
    "elevator": ["elevator"],
    "self check-in": ["self check-in", "keypad", "smart lock", "lockbox", "building staff"],
    "private entrance": ["private entrance"],
    # Building and fitness
    "gym": ["gym", "exercise equipment", "fitness center", "shared gym", "private gym",
            "gym in building", "shared gym in building", "private gym in building"],
    # Family
    "crib": ["crib", "travel crib", "pack 'n play/travel crib", "pack n play"],
    "high chair": ["high chair", "standalone high chair", "folding or convertible high chair",
                   "booster seat high chair"],
    "children's books and toys": ["children's books and toys", "children's books",
                                  "children's toys"],
    "childproofing": ["baby safety gates", "stair gate", "window guards", "outlet covers",
                      "fireplace guards", "table corner guards"],
    "playground": ["playground", "outdoor playground"],
    # Policies and services
    "pets allowed": ["pets allowed", "pet friendly", "welcoming cats and dogs only",
                     "welcoming dogs only"],
    "smoking allowed": ["smoking allowed", "designated smoking areas"],
    "long term stays allowed": ["long term stays allowed"],
    "luggage dropoff allowed": ["luggage dropoff allowed"],
    "cleaning available": ["cleaning available during stay", "housekeeping"],
    "cleaning products": ["cleaning products"],
    "breakfast": ["breakfast", "free breakfast available", "breakfast available for a fee"],
    # Accessibility
    "single level home": ["single level home", "single level property"],
    "wheelchair accessible": ["wheelchair accessibility", "wheelchair-accessible path of travel",
                              "wheelchair-accessible parking"],
}

# spaCy fallback (step 3 in amenity_match.py): when an amenity is not close to any alias,
# its noun phrases are lemmatised and looked up here. Multi-word keys are tried first, then
# the head noun of each phrase, then the nouns modifying it (so "Whirlpool refrigerator" is
# a refrigerator, "window AC unit" is air conditioning, and "GE stainless steel electric
# stove" is a stove).
AMENITY_KEYWORDS = {
    # multi-word phrases (lemmatised)
    "hair dryer": "hair dryer", "pool table": "pool table", "ping pong": "ping pong table",
    "hot tub": "hot tub", "fire pit": "fire pit", "smoke detector": "smoke alarm",
    "smoke alarm": "smoke alarm", "carbon monoxide": "carbon monoxide alarm",
    "first aid": "first aid kit", "coffee maker": "coffee maker", "ev charger": "ev charger",
    "sound system": "sound system", "high chair": "high chair", "washing machine": "washer",
    "ice maker": "ice maker", "rice maker": "rice maker", "mini fridge": "mini fridge",
    "mini refrigerator": "mini fridge", "charging station": "ev charger",
    "charge station": "ev charger",
    "outdoor kitchen": "outdoor kitchen", "outdoor shower": "outdoor shower",
    "fireplace guard": "childproofing",
    "window guard": "childproofing", "outlet cover": "childproofing",
    "body soap": "body soap", "hot water": "hot water", "game console": "game console",
    "security camera": "security cameras", "air conditioning": "air conditioning",
    # single nouns
    "wifi": "wifi", "internet": "wifi", "ethernet": "ethernet", "desk": "dedicated workspace",
    "workspace": "dedicated workspace", "ac": "air conditioning", "a/c": "air conditioning",
    "heater": "heating", "heating": "heating", "fan": "fan", "fireplace": "fireplace",
    "kitchen": "kitchen", "kitchenette": "kitchenette", "refrigerator": "refrigerator",
    "fridge": "refrigerator", "freezer": "freezer", "microwave": "microwave", "oven": "oven",
    "stove": "stove", "stovetop": "stove", "cooktop": "stove", "dishwasher": "dishwasher",
    "kettle": "kettle", "toaster": "toaster", "blender": "blender", "espresso": "coffee maker",
    "nespresso": "coffee maker", "keurig": "coffee maker", "washer": "washer",
    "dryer": "dryer", "iron": "iron", "hanger": "hangers",
    "closet": "clothing storage", "wardrobe": "clothing storage", "dresser": "clothing storage",
    "shampoo": "shampoo", "conditioner": "conditioner", "soap": "body soap",
    "bathtub": "bathtub", "bidet": "bidet", "towel": "towels", "linen": "bed linens",
    "extinguisher": "fire extinguisher", "safe": "safe", "tv": "tv", "hdtv": "tv",
    "television": "tv", "stereo": "sound system", "speaker": "sound system",
    "console": "game console", "book": "books", "game": "games", "piano": "piano", "pool": "pool",
    "jacuzzi": "hot tub", "sauna": "sauna", "grill": "bbq grill", "bbq": "bbq grill",
    "barbecue": "bbq grill", "patio": "patio or balcony", "balcony": "patio or balcony",
    "lanai": "patio or balcony", "backyard": "backyard", "yard": "backyard",
    "garden": "backyard", "firepit": "fire pit", "parking": "parking", "garage": "parking",
    "driveway": "parking", "elevator": "elevator", "lift": "elevator", "keypad": "self check-in",
    "lockbox": "self check-in", "gym": "gym", "fitness": "gym", "crib": "crib",
    "shower": "shower", "bike": "bikes", "bicycle": "bikes",
    "housekeeping": "cleaning available", "breakfast": "breakfast", "pet": "pets allowed",
}

# Raw amenities that are really room counts, unit sizes, nearby places or views, not
# amenities. They stay in the raw `amenities` column but are not matched to a standard name.
AMENITY_SKIP_PATTERN = (
    r"\bnear(by)?\b|\bview\b|^\d+(\.\d+)? (private )?(bed|bath)rooms?$|^unit size:"
    r"|\bsteps? to reach\b|^in (the|a) |^on (the|a) |^by the |^next to "
)

# Fuzzy-match cut-off (0-100, rapidfuzz ratio). 90 lets through spelling variants such as
# "fire pit"/"firepit" or "wi-fi"/"wifi" but not different amenities such as "washer"/"dishwasher".
AMENITY_FUZZY_CUTOFF = 90

# Yes/no amenity columns, each set from the standard amenity names above.
AMENITY_FLAGS = {
    "has_pool": "pool",
    "has_hot_tub": "hot tub",
    "has_wifi": "wifi",
    "has_kitchen": "kitchen",
    "has_parking": "parking",
    "has_air_conditioning": "air conditioning",
    "has_washer": "washer",
    "has_gym": "gym",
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
    "amenities_count", *AMENITY_FLAGS, "amenities", "amenities_std",
    "check_in_time", "checkout_time", "pets_allowed", "house_rules",
    "description", "check_in", "check_out", "scraped_at",
]
