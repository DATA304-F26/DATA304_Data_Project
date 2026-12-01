# DATA304 Data Project: Airbnb vs. Vrbo short-term rentals

## Purpose

We compare short-term rental listings on **Airbnb** and **Vrbo** in five US markets:
**Boston, Chicago, Los Angeles, Nashville and New York**. The comparison covers price per night, size,
ratings, amenities and location. This repository holds everything needed to go from raw scraped data
to one clean, analysis-ready table (`data/processed/listings_clean.csv`, 2,058 listings).

## Data sources

| Source | How it was collected | Raw files |
|---|---|---|
| Airbnb search and listing pages | Our own scraper (`src/parsers/airbnb.py`). It uses Airbnb's public web GraphQL endpoints with a browser TLS fingerprint (`curl_cffi`). Search filters: entire home/apt, 2 adults, one stay window per city | `data/raw/airbnb/dataset_airbnb_<city>.csv` |
| Vrbo search and listing pages | Our own scraper (`src/parsers/vrbo.py`), sent through the Apify Unblocker proxy because Vrbo blocks direct requests | `data/raw/vrbo/dataset_vrbo_<city>.csv` |

Each scrape is saved exactly as collected, one file per platform and city, and is never edited by hand.
The CSV files use Apify's dataset-export format (nested fields flattened into
columns such as `host/name` and `amenities/0`). New runs of the local scraper save JSON in the same folders, and the
cleaner reads both formats. `data/raw/archive/` holds early test scrapes and a reference Inside Airbnb file. The
pipeline does not use them (see the data-quality log).

All raw data is under 50 MB in total, so it is committed directly.

## How to reproduce

**Requirements:** Python 3.11 or newer (developed and tested on 3.14), with bash on macOS or Linux (on Windows, use WSL or Git Bash).

```bash
git clone https://github.com/CyberA183/DATA304_Data_Project.git
cd DATA304_Data_Project

# 1. Create the environment (once)
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt   # includes spaCy's en_core_web_sm model
#    (or do steps 1 and 2 in one go with: ./run_pipeline.sh --setup --clean-only)

# 2. Rebuild the processed dataset from the committed raw data
./run_pipeline.sh --clean-only
```

Step 2 overwrites `data/processed/listings_clean.csv` and `data/processed/cleaning_report.md`. With the committed raw data
the CSV is byte-for-byte identical to the committed one. It needs no network, API keys or manual steps.

### Collecting new data (optional)

Scraping hits the live websites, so results change over time. It also adds new raw files, which change the processed dataset.

1. Edit **`config.yaml`**. This is where you set the cities, platforms, `max_listings` per city, stay dates and filters, so you never need to change the Python code.
2. For Vrbo only: `cp .env.example .env` and put your proxy URL in `VRBO_PROXY_URL`. Without it, Vrbo is skipped with a warning and Airbnb still runs.
3. Run the full pipeline (scrape, then clean):

```bash
./run_pipeline.sh                    # uses config.yaml
./run_pipeline.sh --config my.yaml   # or a different settings file
./run_pipeline.sh --scrape-only      # collect only
```

For a one-off run, settings can also be overridden on the command line:
`python scripts/scrape.py --city "Austin, TX" --max-listings 25 --platforms airbnb`.
By default the scraper skips listings already saved in `data/raw/`, so each run adds new listings.

### Notebook version

`notebooks/pipeline.ipynb` runs the same pipeline top to bottom with all of the cleaning code shown inline, and
writes the same output files. Open it with `jupyter lab` from the activated environment and choose *Run All*.
Scraping inside the notebook is off unless you set `RUN_SCRAPE = True`. The notebook is generated from `src/cleaning/`
by `python scripts/build_notebook.py`, so the notebook and scripts always match. Re-run that command after editing the cleaning code.

### Run order

```
config.yaml ─┐
             ├─► scripts/scrape.py  ──► data/raw/<platform>/*.json   (optional, live websites)
.env ────────┘          │
                        ▼
             scripts/clean.py  ──► data/processed/listings_clean.csv
             (src/cleaning/)        data/processed/cleaning_report.md
```

`run_pipeline.sh` runs these two steps in order. Inside `src/cleaning/` the data flows
`load.py → transform.py (uses parse.py) → pipeline.py → quality.py`.

## Repository map

```
.
├── README.md                  this file
├── config.yaml                ← edit this: cities, max listings, dates, platforms, paths
├── run_pipeline.sh            one command: scrape → clean (flags: --clean-only, --scrape-only, --setup)
├── requirements.txt           Python packages
├── .env.example               template for the Vrbo proxy URL (copy to .env; .env is git-ignored)
├── data/
│   ├── raw/                   raw data as collected, never edited by hand
│   │   ├── airbnb/            one file per city
│   │   ├── vrbo/              one file per city
│   │   └── archive/           early test scrapes + reference file (not used by the pipeline)
│   └── processed/
│       ├── listings_clean.csv final clean dataset (one row per listing)
│       └── cleaning_report.md  row counts + remaining data-quality notes from the last run
├── scripts/
│   ├── scrape.py              reads config.yaml, scrapes each platform × city
│   ├── clean.py               reads config.yaml, cleans data/raw → data/processed
│   └── build_notebook.py      regenerates notebooks/pipeline.ipynb from src/cleaning
├── src/
│   ├── config.py              loads config.yaml, defaults, stay dates
│   ├── run_scrape.py          scraping jobs: search → listing details → raw JSON file
│   ├── parsers/               Airbnb / Vrbo clients, HTTP client with retries & proxy
│   └── cleaning/
│       ├── constants.py       lookup tables, common amenity list, output column order
│       ├── load.py            read raw JSON / flattened CSV into one shape
│       ├── parse.py           value parsers: prices, room counts, locations, text
│       ├── amenity_match.py   raw amenity text → common amenity names (fuzzy + spaCy)
│       ├── transform.py       one raw listing → one clean row
│       ├── pipeline.py        combine, drop bad rows, de-duplicate, type, write files
│       └── quality.py         data-quality summary for the report
├── notebooks/
│   ├── pipeline.ipynb         full pipeline in notebook form
│   └── explore.ipynb          early exploration
├── docs/
│   └── data_quality_log.md    problems found → fixes → where in the code
├── draft2/                    earlier single-file cleaning drafts (superseded by src/cleaning)
└── 304 Report/                report drafts
```

## Data-quality log

See [`docs/data_quality_log.md`](docs/data_quality_log.md). It lists each problem found in the raw data, the fix
applied and the function that applies it. Each pipeline run also writes `data/processed/cleaning_report.md` with
row counts and the issues that remain.

## Team

Commits come from every team member; see the GitHub contributor history.
