# Cleaning report

Generated 2026-12-01T01:34:39+00:00 by `scripts/clean.py`. Output: `listings_clean.csv` (2058 rows, 74 columns).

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
| **Final rows** (74 columns) | **2058** |

## Listings by market and platform

| Market | airbnb | vrbo | Total |
|---|---|---|---|
| Boston | 327 | 82 | 409 |
| Chicago | 319 | 84 | 403 |
| Los Angeles | 352 | 50 | 402 |
| Nashville | 381 | 41 | 422 |
| New York | 350 | 72 | 422 |
| **Total** | **1729** | **329** | **2058** |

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

### Currency

| `price_currency` | Listings |
|---|---|
| USD | 2058 |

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
