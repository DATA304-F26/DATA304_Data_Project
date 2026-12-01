# Cleaning report

Generated 2026-12-01T17:35:22+00:00 by `scripts/clean.py`. Output: `listings_clean.csv` (2058 rows, 59 columns).

## Input files (10)

- `dataset_airbnb_boston.csv`
- `dataset_airbnb_chicago.csv`
- `dataset_airbnb_los_angeles.csv`
- `dataset_airbnb_nashville.csv`
- `dataset_airbnb_new_york.csv`
- `dataset_vrbo_boston.csv`
- `dataset_vrbo_chicago.csv`
- `dataset_vrbo_los_angeles.csv`
- `dataset_vrbo_nashville.csv`
- `dataset_vrbo_new_york.csv`

## Row counts

| Step | Rows |
|---|---|
| Raw rows loaded | 2058 |
| Rows dropped for missing platform or id | 0 |
| Duplicate listings removed (same platform + id) | 0 |
| **Final rows** (59 columns) | **2058** |

## Listings by market and platform

| Market | airbnb | vrbo | Total |
|---|---|---|---|
| Boston | 327 | 82 | 409 |
| Chicago | 319 | 84 | 403 |
| Los Angeles | 352 | 50 | 402 |
| Nashville | 381 | 41 | 422 |
| New York | 350 | 72 | 422 |
| **Total** | **1729** | **329** | **2058** |

## Integration & validation

### Row counts per input file

Raw fields are the distinct fields in each export; they are mapped onto **59 output columns**.

| Input file | Raw fields | Raw rows | Rows in final table | Rows removed |
|---|---|---|---|---|
| `dataset_airbnb_boston.csv` | 36 | 327 | 327 | 0 |
| `dataset_airbnb_chicago.csv` | 36 | 319 | 319 | 0 |
| `dataset_airbnb_los_angeles.csv` | 36 | 352 | 352 | 0 |
| `dataset_airbnb_nashville.csv` | 31 | 381 | 381 | 0 |
| `dataset_airbnb_new_york.csv` | 36 | 350 | 350 | 0 |
| `dataset_vrbo_boston.csv` | 22 | 82 | 82 | 0 |
| `dataset_vrbo_chicago.csv` | 22 | 84 | 84 | 0 |
| `dataset_vrbo_los_angeles.csv` | 22 | 50 | 50 | 0 |
| `dataset_vrbo_nashville.csv` | 22 | 41 | 41 | 0 |
| `dataset_vrbo_new_york.csv` | 22 | 72 | 72 | 0 |
| **Total** | **40** distinct | **2058** | **2058** | **0** |

### Key uniqueness

| Check | Result | Status |
|---|---|---|
| `(platform, id)` is unique | 2058 rows, 2058 distinct keys | PASS |
| `platform` and `id` are never blank | 0 blank | PASS |
| `id` is stored as exact digits (not rounded into a float like `1.2e18`) | 2058 of 2058 rows | PASS |
| `platform` is only `airbnb` or `vrbo` | airbnb, vrbo | PASS |

### Allowed ranges

**FAIL** means an impossible value (a cleaning bug). **WARN** means a possible but unusual value that is kept and worth a look.

| Rule | Rows checked | Rows breaking it | Status |
|---|---|---|---|
| `rating` between 0 and the platform's scale (5 Airbnb, 10 Vrbo) | 1981 | 0 | PASS |
| `rating_out_of_5` between 0 and 5 | 1981 | 0 | PASS |
| Category ratings (`rating_<category>`, 6 columns) between 0 and 5 | 1633 | 0 | PASS |
| `price_per_night` > 0 | 2058 | 0 | PASS |
| `price_total` > 0 | 2058 | 0 | PASS |
| `price_nights` between 1 and 30 | 2058 | 0 | PASS |
| `price_total` = `price_per_night` × `price_nights` (within 1%) | 2058 | 0 | PASS |
| `price_original_per_night` ≥ `price_per_night` (a discount never raises the price) | 810 | 0 | PASS |
| `is_discounted` is True exactly when the original price is higher | 2058 | 0 | PASS |
| `lat` between -90 and 90, `lng` between -180 and 180, not (0, 0) | 2058 | 0 | PASS |
| `bedrooms`, `beds`, `baths` ≥ 0 and `guests` ≥ 1 | 2058 | 0 | PASS |
| `reviews_count` ≥ 0 | 2011 | 0 | PASS |
| `host_response_rate_pct` between 0 and 100 | 1702 | 0 | PASS |
| `host_rating_avg` between 0 and 5 | 1729 | 0 | PASS |
| `amenities_count` equals the number of items in `amenities` | 2058 | 0 | PASS |
| Each `has_*` flag is True exactly when its standard name is in `amenities_std` | 2058 | 0 | PASS |
| `check_in_time` / `checkout_time` are valid 24-hour times (HH:MM) | 328 | 0 | PASS |
| `bedrooms` ≤ 10, `baths` ≤ 10, `beds` ≤ 30, `guests` ≤ 30 | 2058 | 0 | PASS |
| `price_per_night` ≤ $5,000 | 2058 | 1 | **WARN** |
| `distance_to_center_km` ≤ 40 (listing is in or near the searched city) | 2058 | 1 | **WARN** |
| A `rating` comes with at least one review | 1981 | 9 | **WARN** |
| `host_years_hosting` ≤ 18 (Airbnb launched in 2008) | 1728 | 0 | PASS |

### Required columns (must never be blank)

| Required column | Blank rows | Status |
|---|---|---|
| `platform` | 0 | PASS |
| `id` | 0 | PASS |
| `name` | 0 | PASS |
| `property_type` | 0 | PASS |
| `market` | 0 | PASS |
| `city` | 0 | PASS |
| `state` | 0 | PASS |
| `lat` | 0 | PASS |
| `lng` | 0 | PASS |
| `price_total` | 0 | PASS |
| `price_nights` | 0 | PASS |
| `price_per_night` | 0 | PASS |
| `amenities` | 0 | PASS |

### Spot checks against the raw files

10 listings (5 per platform, random seed 304) are looked up in their raw file by `(platform, id)`. The raw value is re-read with simple, separate parsing and compared with the cleaned value. Airbnb's raw price is the stay total; Vrbo's is per night. Bedrooms are compared only when the raw text states them. **10 of 10 match.**

| Platform | id | Name | Price raw → clean | Rating raw → clean | Reviews raw → clean | Bedrooms raw → clean | Match |
|---|---|---|---|---|---|---|---|
| airbnb | `39045406` | Beautiful 2 bedroom in historical Fort H | 755 → 755 (total) | 4.79 → 4.79 | 418 → 418 | 2 → 2 | PASS |
| airbnb | `1177500655441331249` | Serene City Getaway: Bay Ridge Haven | 835 → 835 (total) | 4.67 → 4.67 | 144 → 144 | 0 → 0 | PASS |
| airbnb | `1555992373725660254` | Luxury Everett 2BR–2BA w/ Pool, Gym & Pa | 1,112 → 1,112 (total) | 4.95 → 4.95 | 99 → 99 | 2 → 2 | PASS |
| airbnb | `14223919` | Spacious Tudor Home with Deck and Hillsi | 1,399 → 1,399 (total) | 4.96 → 4.96 | 331 → 331 | 2 → 2 | PASS |
| airbnb | `588278699426091171` | Warm and Cozy Guest Favorite in Lincoln  | 575 → 575 (total) | 4.80 → 4.80 | 196 → 196 | 1 → 1 | PASS |
| vrbo | `138470766` | K-Town Light-Filled 2BD Home - EV Parkin | 318 → 318 (per night) | – → – | 0 → 0 | 2 → 2 | PASS |
| vrbo | `139082383` | Haven in Heart of Hollywood with Pool &  | 296 → 296 (per night) | – → – | 0 → 0 | 2 → 2 | PASS |
| vrbo | `134743940` | Remodeled 2-bedroom apartment w/ bonus r | 186 → 186 (per night) | 8 → 8 | 3 → 3 | 2 → 2 | PASS |
| vrbo | `109110724` | Charming 3-bedroom house in amazing Chic | 322 → 322 (per night) | 9.60 → 9.60 | 19 → 19 | 3 → 3 | PASS |
| vrbo | `113220924` | The Nashville Playground: 5BR Home with  | 427 → 427 (per night) | 9 → 9 | 26 → 26 | 4 → 4 | PASS |

### How the sources were combined

The 10 raw files are **stacked (appended), not joined**: each row is one listing from one platform, so there is no join key and no match rate between sources. Both platforms are mapped onto the same columns (`transform.py`) and identified by `(platform, id)`.

**Possible same property on both platforms.** A Vrbo and an Airbnb listing are flagged when they are within 0.5 km of each other and their names are at least 85% similar, and their bedroom counts differ by at most 1 (Vrbo often lists a studio as 1 bedroom). These rows are **kept**: each is a real, separate listing with its own price and reviews, but cross-platform comparisons may count the property twice.

- Likely cross-listed pairs: **12** (12 of 329 Vrbo listings, 3.6%)
- By market: Boston 5, Chicago 5, Los Angeles 1, Nashville 1
- The nightly prices below were quoted for different stay dates and lengths on each platform, so they are shown for reference only and are not a like-for-like price comparison.

| Market | Vrbo id | Airbnb id | Name | Distance (km) | Name similarity | Bedrooms (Vrbo / Airbnb) | Vrbo $/night | Airbnb $/night |
|---|---|---|---|---|---|---|---|---|
| Boston | `72109926` | `52637370` | Amazing Location in Little Italy with Ro | 0.33 | 1.0 | 1 / 1 | 485 | 373 |
| Boston | `89507932` | `749934515407659019` | Ideal North End 1brm Central To Everythi | 0.35 | 1.0 | 1 / 1 | 422 | 181 |
| Boston | `102578701` | `1045978037009332079` | Primo North End Studio | 0.22 | 1.0 | 1 / 0 | 367 | 151.60 |
| Boston | `137123950` | `1790042790266964404` | Sunlit Bow Window Studio / Back Bay | 0.0 | 1.0 | – / 0 | 186 | 100 |
| Boston | `93528183` | `804990982383837603` | The Heart of Southie (Garage + Roof Deck | 0.1 | 1.0 | 2 / 2 | 482 | 313.20 |
| Chicago | `131601213` | `1736582152399401356` | 29th Floor 2BR Suite with Balcony and Gy | 0.49 | 1.0 | 2 / 2 | 563 | 238.80 |
| Chicago | `136379372` | `1596684899969253542` | Chic Studio in the Heart of the Gold Coa | 0.13 | 1.0 | – / 0 | 227 | 103.40 |
| Chicago | `136489152` | `1433559258830968447` | Homey 1BR Space Apartment | 0.01 | 1.0 | 1 / 1 | 199 | 100 |
| Chicago | `129275814` | `1670837602810314349` | Studio Near Wrigley • Sleeps 4 • Games • | 0.13 | 0.98 | 1 / 0 | 280 | 120 |
| Chicago | `66471664` | `42952113` | ❤️ Stylish and Cozy 2BR in Logan Square! | 0.1 | 1.0 | 2 / 2 | 216 | 136.60 |
| Los Angeles | `135629625` | `1665418728997760012` | Historic Sunset Strip Suite w/ Pool & Ja | 0.0 | 1.0 | 1 / 1 | 847 | 633.40 |
| Nashville | `137359570` | `1744477645163708475` | New Luxury Nashville Retreat+Golf Simula | 0.32 | 0.91 | 4 / 4 | 447 | 363 |

## Data-quality notes (remaining after cleaning)

Fixes already applied are listed in `docs/data_quality_log.md`.

### Missing values in key columns

| Column | Missing | % of 2058 | airbnb | vrbo |
|---|---|---|---|---|
| `bedrooms` | 25 | 1.2% | 14 | 11 |
| `beds` | 16 | 0.8% | 11 | 5 |
| `baths` | 54 | 2.6% | 1 | 53 |
| `guests` | 43 | 2.1% | 0 | 43 |
| `rating` | 77 | 3.7% | 47 | 30 |
| `reviews_count` | 47 | 2.3% | 47 | 0 |
| `check_in` | 710 | 34.5% | 381 | 329 |

### Mostly blank, but kept on purpose

These columns are blank for one platform because that platform does not publish the field (or, for `price_original_per_night`, because the listing has no discount). They are kept for analyses within the platform that has them.

| Column | % blank of 2058 | % blank airbnb | % blank vrbo | Why |
|---|---|---|---|---|
| `rating_label` | 85.9% | 100% | 12% | Vrbo only: Airbnb shows no rating word ("Exceptional", "Wonderful") |
| `check_in_time` | 84.1% | 100% | 0% | Vrbo only: Airbnb house rules in this data never give a check-in time |
| `checkout_time` | 84.5% | 100% | 3% | Vrbo only: Airbnb house rules in this data never give a checkout time |
| `rating_*` (6 columns) | 20.7% | 6% | 100% | Airbnb only: per-category ratings (accuracy, check-in, cleanliness, communication, location, value) |
| `is_exact_location` | 16.0% | 0% | 100% | Airbnb only: Vrbo does not say whether coordinates are exact |
| `host_*` (6 columns) | 16.0% | 0% | 100% | Airbnb only: Vrbo does not publish host details |
| `price_original_per_night` | 60.6% | 57% | 82% | Both platforms: blank means the listing has no discount (`is_discounted = False`) |

### Checks

- **Price per night:** min $41, median $210, max $6,539. 81 extreme high values (> Q3 + 3×IQR) are kept but worth checking.
- **Approximate coordinates** (`is_exact_location = False`): 1145
- **More than 40 km from the searched city centre:** 1
- **City differs from the searched market** (suburbs, boroughs): 613
- **No reviews yet:** 86

### Nights in quoted price

| `price_nights` | Listings |
|---|---|
| 5 | 1501 |
| 3 | 329 |
| 1 | 153 |
| 2 | 72 |
| 6 | 3 |

### Room type

| `room_type` | Listings |
|---|---|
| Entire home/apt | 1715 |
| (missing) | 329 |
| Private room | 14 |

### Property type (top 10)

| `property_type` | Listings |
|---|---|
| Entire rental unit | 1087 |
| Entire home | 227 |
| Apartment | 172 |
| Entire condo | 141 |
| House | 81 |
| Entire guest suite | 68 |
| Entire guesthouse | 67 |
| Entire loft | 50 |
| Hotel | 37 |
| Entire serviced apartment | 28 |
