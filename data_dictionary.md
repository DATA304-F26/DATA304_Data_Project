# Data Dictionary: `listings_clean.csv`

Combined Airbnb and VRBO short-term rental listings, one row per listing.

- **Rows:** 2,058 (1,729 Airbnb, 329 VRBO)
- **Columns:** 59 (updated for privacy purposes)
- **Markets:** Boston, Chicago, Los Angeles, Nashville, New York
- **Scrape date:** 2026-12-01 

**Type key:** `string`, `text` (free-form string), `integer`, `float`, `boolean`, `categorical` (string with a fixed set of values), `date` (YYYY-MM-DD), `datetime` (ISO 8601, UTC), `time` (HH:MM, 24-hour).



---

## 1. Identification

| Column | Type | Meaning | Allowed values |
|---|---|---|---|
| `platform` | categorical | Site the listing was scraped from. | `airbnb`, `vrbo`. No nulls. |
| `id` | integer | Platform-native listing ID. Unique across the file.  | Positive integer, 5506 to 1830029198583683457. No nulls. |
| `name` | string | Listing title as shown on the platform.  | Any non-empty text. No nulls. |

## 2. Property and location

| Column | Type | Meaning | Allowed values |
|---|---|---|---|
| `property_type` | categorical | Platform-native property label. The two platforms use different vocabularies. | **Airbnb (22):** Entire rental unit, Entire home, Entire condo, Entire guest suite, Entire guesthouse, Entire loft, Entire serviced apartment, Entire townhouse, Entire bungalow, Room in aparthotel, Private room in home, Room in hotel, Entire cottage, Camper/RV, Private room in guest suite, Entire villa, Casa particular, Private room in resort, Entire place, Entire cabin, Treehouse, Room in boutique hotel.<br>**VRBO (9):** Apartment, House, Hotel, Condo, Hostel, Houseboat, Villa, Bed & breakfast, Aparthotel.<br>No nulls. |
| `room_type` | categorical | Whether the guest rents the whole place or a room in it (Airbnb only) | `Entire home/apt` (1,715), `Private room` (14). |
| `market` | categorical | Target city the listing was collected for. | `Boston`, `Chicago`, `Los Angeles`, `Nashville`, `New York`. No nulls. |
| `city` | string | City or neighborhood name reported by the listing. More specificthan `market` (for example Brooklyn, Cambridge, West Hollywood). | 88 distinct values (82 Airbnb, 17 VRBO). No nulls. |
| `state` | categorical | US state abbreviation of the listing. | `CA`, `IL`, `MA`, `NJ`, `NY`, `TN`. No nulls. The `New York` market includes both NY (245) and NJ (177) listings. |
| `lat` | float | Latitude in decimal degrees. May be approximate on Airbnb .  | 33.727945 to 42.45999. No nulls. |
| `lng` | float | Longitude in decimal degrees. | -118.68419 to -70.93363. No nulls. |
| `is_exact_location` | boolean | Whether the coordinates are the listing's exact location (`False` means approximate). Airbnb only. | `True` (584), `False` (1,145). Null for all VRBO rows. |
| `distance_to_center_km` | float | Distance in kilometers from the listing to the center point of the city in the market field.  | 0.03 to 40.68. No nulls. |

## 3. Capacity

| Column | Type | Meaning | Allowed values |
|---|---|---|---|
| `guests` | integer  | Maximum number of guests. | Whole numbers 1 to 18. 43 nulls, all VRBO. |
| `bedrooms` | integer  | Number of bedrooms. | Whole numbers 0 to 7. `0` indicates a studio. 25 nulls (14 Airbnb, 11 VRBO). |
| `beds` | integer  | Number of beds. | Whole numbers 1 to 22. 16 nulls (11 Airbnb, 5 VRBO). |
| `baths` | float | Number of bathrooms. Half baths count as 0.5. | 0 to 9 in steps of 0.5. 54 nulls (1 Airbnb, 53 VRBO). |

## 4. Pricing

All prices are assumed to be US dollars. The currency is not recorded in the file.

| Column | Type | Meaning | Allowed values |
|---|---|---|---|
| `price_total` | float | Total price quoted for the stay of `price_nights` nights. | 41 to 19,616. No nulls. |
| `price_nights` | integer | Number of nights the quote covers. | Airbnb: 5 (1,501), 1 (153), 2 (72), 6 (3). VRBO: always 3. No nulls. |
| `price_per_night` | float | `price_total / price_nights`, rounded (to 1 decimal for Airbnb, to a whole dollar for VRBO). Differs from the exact quotient by at most about 0.33. | 41 to 6,539. No nulls. |
| `price_original_per_night` | float | Nightly price before the discount. Only present when the listing is discounted. Always greater than `price_per_night` when present. | 90.4 to 7,239. Null for 1,248 undiscounted rows. |
| `is_discounted` | boolean | `True` exactly when `price_original_per_night` is present. | `True` (810), `False` (1,248). No nulls. |

## 5. Ratings and reviews

Airbnb rates on a 5-point scale and VRBO on a 10-point scale. Use `rating_out_of_5` for cross-platform comparison.

| Column | Type | Meaning | Allowed values |
|---|---|---|---|
| `rating` | float | Overall guest rating on the platform's native scale. | Observed 4.0 to 10.0. Airbnb values are at most 5.0; VRBO values are at most 10.0. 77 nulls (47 Airbnb, 30 VRBO). |
| `rating_scale` | integer | Maximum possible value of `rating` for this row's platform. | `5` (Airbnb), `10` (VRBO). No nulls. |
| `rating_out_of_5` | float | `rating / rating_scale * 5`, so both platforms share one scale. | 2.5 to 5.0. Null whenever `rating` is null (77). |
| `rating_label` | categorical | Descriptive text badge attached to the rating. VRBO only. | `Exceptional` (166), `Loved by Guests` (45), `Wonderful` (29), `Very good` (19), `Good` (17), `Excellent` (14). Null for all Airbnb rows and 39 VRBO rows. |
| `rating_accuracy` | float | Airbnb sub-rating: listing matched its description. 5-point scale. | 4.2 to 5.0, one decimal. 425 nulls (all 329 VRBO plus 96 Airbnb). |
| `rating_checkin` | float | Airbnb sub-rating: check-in experience. 5-point scale. | 3.8 to 5.0, one decimal. 425 nulls (same pattern). |
| `rating_cleanliness` | float | Airbnb sub-rating: cleanliness. 5-point scale. | 3.9 to 5.0, one decimal. 425 nulls (same pattern). |
| `rating_communication` | float | Airbnb sub-rating: host communication. 5-point scale. | 4.2 to 5.0, one decimal. 425 nulls (same pattern). |
| `rating_location` | float | Airbnb sub-rating: location. 5-point scale. | 4.1 to 5.0, one decimal. 425 nulls (same pattern). |
| `rating_value` | float | Airbnb sub-rating: value for price. 5-point scale. | 4.0 to 5.0, one decimal. 425 nulls (same pattern). |
| `reviews_count` | integer  | Number of guest reviews for the listing. | Whole numbers 0 to 4,150. 47 nulls, all Airbnb. 39 listings have 0 reviews. |

## 6. Host and badges (Airbnb only)

All columns in this section are null for every VRBO row (329) unless noted.

| Column | Type | Meaning | Allowed values |
|---|---|---|---|
| `is_guest_favorite` | boolean | Listing carries Airbnb's "Guest favorite" badge. | `True` (1,074), `False` (655). |
| `is_superhost` | boolean | Host has Superhost status. | `True` (1,240), `False` (489). |
| `host_is_verified` | boolean | Host's identity is verified. | `True` (1,714), `False` (15). |
| `host_rating_count` | integer  | Total number of ratings received across all of the host's listings. | Whole numbers 1 to 67,122. 26 additional Airbnb nulls. |
| `host_rating_avg` | float | Host's average rating across all listings, 5-point scale. | 0 to 5. The value `0` appears on 26 listings and likely means "no rating available" rather than a true zero. |
| `host_years_hosting` | integer | Whole years the host has been on the platform. | Whole numbers 0 to 15. 1 additional Airbnb null. |
| `host_response_rate_pct` | integer  | Percent of inquiries the host responds to. | Whole numbers 68 to 100. 27 additional Airbnb nulls. |
| `host_response_time` | categorical | Typical host response time. | `Responds within an hour` (1,615), `Responds within a few hours` (70), `Responds within a day` (13). 31 additional Airbnb nulls. |

## 7. Amenities



| Column | Type | Meaning | Allowed values |
|---|---|---|---|
| `amenities_count` | integer | Number of items in `amenities` | 8 to 101. No nulls. |
| `has_pool` | boolean | Listing offers a pool. | `True` (313), `False` (1,745). No nulls. |
| `has_hot_tub` | boolean | Listing offers a hot tub. | `True` (129), `False` (1,929). No nulls. |
| `has_wifi` | boolean | Listing offers wifi. | `True` (2,053), `False` (5). No nulls. |
| `has_kitchen` | boolean | Listing has a kitchen. | `True` (1,639), `False` (419). No nulls. |
| `has_parking` | boolean | Listing offers parking. | `True` (1,587), `False` (471). No nulls. |
| `has_air_conditioning` | boolean | Listing has air conditioning. | `True` (2,008), `False` (50). No nulls. |
| `has_washer` | boolean | Listing has a washer. | `True` (1,501), `False` (557). No nulls. |
| `has_gym` | boolean | Listing offers a gym. | `True` (487), `False` (1,571). No nulls. |
| `amenities` | string | Full amenity list as shown on the platform, items separated by a space-pipe-space delimiter. | Free text, up to about 2,360 characters. No nulls. |
| `amenities_std` | string | Standardized version of `amenities`: lowercased, with variants collapsed .  | Lowercase text. No nulls. |

## 8. Policies and descriptions

| Column | Type | Meaning | Allowed values |
|---|---|---|---|
| `check_in_time` | time | Earliest check-in time. VRBO only. | `13:00`, `14:00`, `14:30`, `15:00`, `15:30`, `16:00`, `16:30`, `17:00`, `18:00`. Null for all Airbnb rows and 1 VRBO row. |
| `checkout_time` | time | Latest checkout time. VRBO only. | `09:00`, `10:00`, `10:30`, `11:00`, `12:00`, `13:00`. Null for all Airbnb rows and 9 VRBO rows. |
| `pets_allowed` | boolean | Whether pets are permitted. | `True` (606), `False` (1,382). 70 nulls (69 Airbnb, 1 VRBO). |
| `house_rules` | string | House rules, items separated by a space-pipe-space delimiter.  | Text, up to about 1,400 characters. 1 null (VRBO). |
| `description` | string | Listing description written by the host. |  Text. 1 null (in Airbnb). |

## 9. Search window and scrape metadata

These three columns are populated only for Airbnb rows where the search dates were recorded.

| Column | Type | Meaning | Allowed values |
|---|---|---|---|
| `check_in` | date | Check-in date of the search the price was quoted for. | `2026-12-14` only (1,348 rows). Null for all VRBO rows and 381 Airbnb rows. |
| `check_out` | date | Check-out date of that search. | `2026-12-19` only (1,348 rows).  |
| `scraped_at` | datetime | UTC timestamp of the scrape. | Four values, all on 2026-12-01 between 00:24 and 00:34 (UTC).  |

