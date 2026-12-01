# Data-quality log

Problems found in the raw Airbnb and Vrbo exports, how each one is fixed, and where the fix is in the code.
Counts refer to the committed raw data (10 files, 2,058 listings: 1,729 Airbnb and 329 Vrbo).
The pipeline writes its own summary of what is still missing to `data/processed/cleaning_report.md` on every run.

## Fixed in the pipeline

| # | Problem found | Fix applied | Where in the code |
|---|---|---|---|
| 1 | Raw data arrives in two formats: nested JSON from the local scraper, and flattened CSV from Apify, where nested fields become columns such as `amenities/0` or `host/name` | Both formats are read into the same nested shape. CSV columns are rebuilt into lists and dicts. Category names that contain a slash (for example `Pool/Spa`) are kept whole | `src/cleaning/load.py` → `read_raw_file()`, `unflatten()` |
| 2 | Listing IDs are 19-digit numbers (1,267 rows). Reading them as numbers rounds them, which corrupts the ID and breaks de-duplication | CSVs are read with `dtype=str`, and IDs stay text all the way through | `load.py` → `read_raw_file()`; `transform.py` → `identity()` |
| 3 | In the CSVs, `true`/`false` are text and empty cells are `""`. Vrbo amenity lists contain the literal string `"Null"` (30 cells) | Text booleans become real booleans. `""`, `null`, `none`, `nan` and `n/a` become missing | `load.py` → `_scalar()`; `parse.py` → `blank()`, `to_bool()` |
| 4 | The 710 listings in older files (Nashville Airbnb, all Vrbo) have no `search_city` | The searched city is recovered from the file name (`dataset_vrbo_new_york.csv` becomes `New York, NY`, using the cities in `config.yaml`) | `load.py` → `file_metadata()`; `transform.py` → `search_city_for()` |
| 5 | **Prices mean different things on each platform.** On Airbnb, `priceLabel` is the total for the stay (`$1,400` "for 5 nights"). On Vrbo, `priceLabel` is per night and the total is in the qualifier (`$190`, "$570 for 3 nights") | Prices are split into `price_total`, `price_nights` and `price_per_night`. The parser detects which style each row uses | `transform.py` → `price()`; `parse.py` → `parse_price()`, `nights_from()` |
| 6 | Stays are different lengths (Airbnb: 1, 2, 5 or 6 nights; Vrbo: 3 nights), so totals can't be compared | `price_per_night` is the comparable measure. The discounted "original" price is also turned into a per-night value (`price_original_per_night`, `is_discounted`; 810 discounted listings) | `transform.py` → `price()` |
| 7 | **Ratings use different scales.** Airbnb rates out of 5 and Vrbo out of 10 (298 Vrbo ratings are above 5) | `rating_scale` is kept, and the rating is rescaled to `rating_out_of_5` so the platforms can be compared. Ratings outside 0 to scale, or `0` with no reviews, are set to missing | `transform.py` → `ratings()`; `constants.py` → `RATING_SCALE` |
| 8 | Vrbo puts room counts inside the property type: `"Apartment · 2 bedrooms · 3 beds"` (all 329 Vrbo rows) | The text is split into `property_type = "Apartment"`, and the counts feed bedroom and bed parsing | `parse.py` → `split_property_type()`; `transform.py` → `identity()`, `size()` |
| 9 | Bedrooms, beds, baths and guests appear only in free text, written in many ways: "Studio", "1.5 shared baths", "2+ bathrooms", "2 Queen Beds", "1 Double Sofa Bed", "Sleeps 6", "Half-bath" | A regex parser turns this text into numbers (Studio counts as 0 bedrooms, half-bath as 0.5 baths). For Vrbo, the bathroom count can also be taken from the amenity list ("2 bathrooms"), which cut missing Vrbo `baths` from 208 to 53 | `parse.py` → `parse_room_counts()`; `transform.py` → `size()` |
| 10 | Text has HTML tags and entities (1,680 descriptions), non-breaking and narrow spaces (330 names or types), and repeated whitespace | Tags are stripped, `<br>` becomes a line break, entities are unescaped, and spaces are normalised | `parse.py` → `norm_text()`, `clean_description()` |
| 11 | Vrbo's `neighborhood` field often holds a travel time ("8 min drive to the beach", 90 rows) or a prefix ("Within Manhattan", 224 rows) | Travel-time phrases are set to missing, and the "Within " prefix is removed | `parse.py` → `clean_neighborhood()` |
| 12 | Locations are inconsistent: full state names ("Tennessee") vs codes ("MA"), "USA" vs "United States", "New York City" vs "New York", and extra neighbourhood parts in Airbnb subtitles ("The Gulch, Nashville, Tennessee, …") | States become 2-letter codes and countries become ISO codes. City aliases are merged, and the city is read from its fixed position counting from the end of the subtitle | `parse.py` → `split_location()`, `norm_state()`, `norm_country()`; `constants.py` → `CITY_ALIASES` |
| 13 | Searches return suburbs and nearby cities (for example Jersey City for New York, Cambridge for Boston, Calabasas for Los Angeles) | These rows are **kept but labelled**. `market` is the city that was searched, `city` is where the listing actually is, and `distance_to_center_km` is the distance from the market centre, so analysts can filter (for example `distance_to_center_km <= 25`) | `transform.py` → `location()`; `parse.py` → `haversine_km()`; `constants.py` → `CITY_CENTERS` |
| 14 | Coordinates could be impossible (outside ±90/±180, or 0,0) | Any such coordinates are set to missing (none occur in the current data) | `transform.py` → `location()` |
| 15 | Amenity lists repeat items (394 repeats across listings) | Duplicates are removed while keeping order. `amenities_count` is recounted, and 8 `has_*` flags are created from the list | `transform.py` → `amenities()`; `constants.py` → `AMENITY_FLAGS` |
| 16 | House rules are a list on Airbnb but one text block on Vrbo | Both are turned into the same list. From it the pipeline extracts `check_in_time` and `checkout_time` (24-hour), plus `pets_allowed` | `transform.py` → `rules()`; `parse.py` → `parse_time()` |
| 17 | Superhost and guest-favourite status appears in several places (a flag, the host object, the badge list) | All three are combined: true if any source says true | `transform.py` → `ratings()`; `parse.py` → `coalesce_bool()` |
| 18 | The same listing can appear in more than one raw file (re-scrapes, or JSON and CSV copies of one export) | One row is kept per `(platform, id)`: the most recent scrape, then the most complete row. There are 0 duplicates in the current input | `pipeline.py` → `deduplicate()` |
| 19 | Rows without an ID or platform can't be identified | These rows are dropped and the count is reported (0 in the current input) | `pipeline.py` → `drop_unusable()` |
| 20 | Image URLs (`images`, `thumbnail`) are large and not used in the analysis | These fields are dropped | `constants.py` → `DROP_FIELDS` |
| 21 | Integer columns turned into floats once any value was missing, and boolean columns into text | Integer columns use the nullable `Int64` type and flags use nullable `boolean` | `pipeline.py` → `set_types()` |
| 22 | New raw fields added by a scraper change could be silently ignored | Any raw field the cleaner does not map is listed as a warning in the cleaning report | `pipeline.py` → `unmapped_fields()`; `constants.py` → `HANDLED_FIELDS` |

## Known limitations (not fixed, documented)

| Issue | Why it is left as is |
|---|---|
| `check_in` / `check_out` are missing for 710 rows (Nashville Airbnb and all Vrbo files) | Those exports did not record the search dates, and guessing them would invent data. Price per night is still valid. |
| `room_type` is missing for every Vrbo row | Vrbo does not publish this field. Vrbo listings are whole-unit rentals. |
| 14 Airbnb listings are "Private room" even though the search filter was "Entire home/apt" | Airbnb returned them anyway. They are kept so the raw data stays complete; filter on `room_type` if needed. |
| `guests` is missing for 43 Vrbo rows (mostly hotels) | The listing page doesn't state capacity. |
| 1,145 Airbnb coordinates are approximate (`is_exact_location = False`) | Airbnb blurs locations on purpose. `distance_to_center_km` is accurate to within roughly 1 km. |
| 81 nightly prices are very high (above Q3 + 3×IQR, maximum $6,539/night) | These are real luxury or large-group listings, not errors, so they are kept. The report counts them so analysts can decide. |
| Files in `data/raw/archive/` are not cleaned | They are early test scrapes (Oct and Nov), copies of the per-city files, and an unrelated Inside Airbnb file (`listings.csv`, Albany NY). The team's final dataset is the per-city files. |
