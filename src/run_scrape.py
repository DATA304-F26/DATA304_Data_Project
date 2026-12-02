"""Local runner for the Airbnb / Vrbo parsers (no Apify platform account needed for Airbnb).

Writes one raw JSON export per platform and city to data/raw/<platform>/, in the same
shape as the Apify dataset export, so the cleaning step can read it with the other files.

This file is normally not called directly: settings are edited in config.yaml and the
pipeline is run with
    ./run_pipeline.sh            (or)   python scripts/scrape.py

For a single one-off run (from the project root):
    python -m src.run_scrape airbnb --city "Nashville, TN" --limit 100
    python -m src.run_scrape vrbo   --city "Boston, MA"    --limit 50

Vrbo is guarded by DataDome/Akamai and rejects direct requests (HTTP 429), so it needs
a proxy that solves that challenge (e.g. the Apify Unblocker proxy URL). It is read from .env
as VRBO_PROXY_URL (see .env.example) or passed with --proxy.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from .config import ROOT, city_slug
from .parsers.airbnb import AirbnbScraper
from .parsers.http_client import RequestClient
from .parsers.vrbo import VrboScraper

RAW_DIR = ROOT / "data" / "raw"


@dataclass
class ScrapeJob:
    platform: str
    city: str
    limit: int
    checkin: str
    checkout: str
    adults: int = 2
    room_types: list[str] = field(default_factory=lambda: ["Entire home/apt"])
    proxy: str | None = None
    include_existing: bool = False
    raw_dir: Path = RAW_DIR


def existing_ids(platform: str, raw_dir: Path = RAW_DIR) -> set[str]:
    """IDs already saved anywhere under data/raw (JSON or CSV), so new runs add fresh listings."""
    ids: set[str] = set()
    for path in raw_dir.rglob("*"):
        if path.suffix == ".json":
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            for r in data if isinstance(data, list) else [data]:
                if isinstance(r, dict) and r.get("platform") == platform and r.get("id"):
                    ids.add(str(r["id"]))
        elif path.suffix == ".csv":
            try:
                df = pd.read_csv(path, dtype=str, usecols=lambda c: c in ("id", "platform"), encoding="utf-8-sig")
            except Exception:
                continue
            if {"id", "platform"} <= set(df.columns):
                ids.update(df.loc[df["platform"] == platform, "id"].dropna())
    return ids


async def scrape_airbnb(job: ScrapeJob, skip: set[str]) -> list[dict]:
    client = RequestClient(label="airbnb", impersonate="chrome", concurrency=4, min_delay=0.5,
                           static_proxy_url=job.proxy)
    scraper = AirbnbScraper(client)
    filters = {"checkin": job.checkin, "checkout": job.checkout, "adults": str(job.adults),
               "room_types": list(job.room_types)}
    candidates: list[dict] = []
    async for row in scraper.search(query=job.city, extra_filters=filters,
                                    max_listings=job.limit + len(skip) + 40):
        if row["id"] in skip:
            continue
        row["search_rank"] = len(candidates) + 1
        candidates.append(row)
        if len(candidates) >= job.limit + 20:  # spare rows in case some details fail
            break
    print(f"[airbnb] {job.city}: {len(candidates)} search results; fetching details...")

    async def enrich(row):
        det = await scraper.detail(row["id"])
        if not det:
            return None
        merged = {**row, **{k: v for k, v in det.items() if v not in (None, [], {}, "")}}
        # Keeps the search-card price; the detail page has none.
        for k in ("priceLabel", "originalPriceLabel", "priceQualifier"):
            merged[k] = row.get(k)
        return merged

    results = [r for r in await asyncio.gather(*(enrich(r) for r in candidates)) if r]
    return results[: job.limit]


async def scrape_vrbo(job: ScrapeJob, skip: set[str]) -> list[dict]:
    if not job.proxy:
        raise RuntimeError("Vrbo blocks direct requests. Set VRBO_PROXY_URL in .env or pass --proxy "
                           "(e.g. an Apify Unblocker proxy URL).")
    client = RequestClient(label="vrbo", impersonate="chrome", concurrency=4,
                           static_proxy_url=job.proxy, verify=False)
    scraper = VrboScraper(client)
    region = await scraper.typeahead(job.city)
    if not region:
        raise RuntimeError(f"[vrbo] could not resolve region for {job.city!r}")
    rows: list[dict] = []
    async for row in scraper.search(region_id=region["regionId"], region_name=region["regionName"],
                                    checkin=job.checkin, checkout=job.checkout,
                                    max_listings=job.limit + len(skip) + 40):
        if row["id"] in skip:
            continue
        row["search_rank"] = len(rows) + 1
        rows.append(row)
        if len(rows) >= job.limit + 20:
            break
    print(f"[vrbo] {job.city}: {len(rows)} search results; fetching details...")

    async def enrich(row):
        det = await scraper.detail(row["id"])
        if not det:
            return row  # search card alone still has name/price/rating
        merged = {**row, **{k: v for k, v in det.items() if v not in (None, [], {}, "")}}
        merged["url"] = row["url"]
        return merged

    results = await asyncio.gather(*(enrich(r) for r in rows))
    return list(results)[: job.limit]


def run_job(job: ScrapeJob) -> Path | None:
    """Scrapes one platform + city and saves the raw rows. Returns the file written (or None)."""
    skip = set() if job.include_existing else existing_ids(job.platform, job.raw_dir)
    fn = scrape_airbnb if job.platform == "airbnb" else scrape_vrbo
    rows = asyncio.run(fn(job, skip))
    if not rows:
        print(f"[{job.platform}] {job.city}: no new listings found, nothing written")
        return None

    scraped_at = datetime.now(timezone.utc)
    for r in rows:
        r.update(search_city=job.city, check_in=job.checkin, check_out=job.checkout,
                 scraped_at=scraped_at.isoformat(timespec="seconds"))
    out_dir = job.raw_dir / job.platform
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"dataset_{job.platform}_{city_slug(job.city)}_{scraped_at:%Y-%m-%d_%H-%M-%S}.json"
    out.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[{job.platform}] {job.city}: wrote {len(rows)} rows -> {out}")
    return out


def main() -> None:
    start = date.today() + timedelta(days=14)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("platform", choices=["airbnb", "vrbo"])
    ap.add_argument("--city", default="Nashville, TN")
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--checkin", default=start.isoformat())
    ap.add_argument("--checkout", default=(start + timedelta(days=5)).isoformat())
    ap.add_argument("--adults", type=int, default=2)
    ap.add_argument("--proxy", default=os.environ.get("VRBO_PROXY_URL"))
    ap.add_argument("--include-existing", action="store_true",
                    help="don't skip listings already in data/raw")
    args = ap.parse_args()
    run_job(ScrapeJob(platform=args.platform, city=args.city, limit=args.limit, checkin=args.checkin,
                      checkout=args.checkout, adults=args.adults, proxy=args.proxy,
                      include_existing=args.include_existing))


if __name__ == "__main__":
    main()
