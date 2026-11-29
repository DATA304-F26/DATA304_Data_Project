"""Local runner for the Airbnb / Vrbo parsers (no Apify platform needed for Airbnb).

Writes a raw JSON export to data/raw/ in the same shape as the Apify dataset export,
so draft2/wrangle.py can clean it together with the earlier files.

Usage (from the project root):
    python -m src.run_scrape airbnb --limit 100
    python -m src.run_scrape vrbo   --limit 100 --proxy "$VRBO_PROXY_URL"

Vrbo is guarded by DataDome/Akamai and rejects direct requests (HTTP 429), so it needs
a proxy that solves that challenge (e.g. the Apify Unblocker proxy URL). Pass it with
--proxy or the VRBO_PROXY_URL environment variable.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .parsers.airbnb import AirbnbScraper
from .parsers.http_client import RequestClient
from .parsers.vrbo import VrboScraper

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"


def existing_ids(platform: str) -> set[str]:
    """IDs already present in earlier raw exports, so new runs add fresh listings."""
    ids: set[str] = set()
    for path in RAW_DIR.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for r in data if isinstance(data, list) else [data]:
            if isinstance(r, dict) and r.get("platform") == platform and r.get("id"):
                ids.add(str(r["id"]))
    return ids


async def scrape_airbnb(args, skip: set[str]) -> list[dict]:
    client = RequestClient(label="airbnb", impersonate="chrome", concurrency=4, min_delay=0.5,
                           static_proxy_url=args.proxy)
    scraper = AirbnbScraper(client)
    filters = {"checkin": args.checkin, "checkout": args.checkout, "adults": "2",
               "room_types": ["Entire home/apt"]}
    candidates: list[dict] = []
    async for row in scraper.search(query=args.city, extra_filters=filters,
                                    max_listings=args.limit + len(skip) + 40):
        if row["id"] in skip:
            continue
        row["search_rank"] = len(candidates) + 1
        candidates.append(row)
        if len(candidates) >= args.limit + 20:  # spare rows in case some details fail
            break
    print(f"[airbnb] {len(candidates)} search results; fetching details...")

    async def enrich(row):
        det = await scraper.detail(row["id"])
        if not det:
            return None
        merged = {**row, **{k: v for k, v in det.items() if v not in (None, [], {}, "")}}
        # Keep the search-card price; the detail page has none.
        for k in ("priceLabel", "originalPriceLabel", "priceQualifier"):
            merged[k] = row.get(k)
        return merged

    results = [r for r in await asyncio.gather(*(enrich(r) for r in candidates)) if r]
    return results[: args.limit]


async def scrape_vrbo(args, skip: set[str]) -> list[dict]:
    if not args.proxy:
        raise SystemExit("Vrbo blocks direct requests. Pass --proxy or set VRBO_PROXY_URL "
                         "(e.g. an Apify Unblocker proxy URL).")
    client = RequestClient(label="vrbo", impersonate="chrome", concurrency=4,
                           static_proxy_url=args.proxy, verify=False)
    scraper = VrboScraper(client)
    region = await scraper.typeahead(args.city)
    if not region:
        raise SystemExit(f"[vrbo] could not resolve region for {args.city!r}")
    rows: list[dict] = []
    async for row in scraper.search(region_id=region["regionId"], region_name=region["regionName"],
                                    checkin=args.checkin, checkout=args.checkout,
                                    max_listings=args.limit + len(skip) + 40):
        if row["id"] in skip:
            continue
        row["search_rank"] = len(rows) + 1
        rows.append(row)
        if len(rows) >= args.limit + 20:
            break
    print(f"[vrbo] {len(rows)} search results; fetching details...")

    async def enrich(row):
        det = await scraper.detail(row["id"])
        if not det:
            return row  # search card alone still has name/price/rating
        merged = {**row, **{k: v for k, v in det.items() if v not in (None, [], {}, "")}}
        merged["url"] = row["url"]
        return merged

    results = await asyncio.gather(*(enrich(r) for r in rows))
    return list(results)[: args.limit]


def main() -> None:
    start = date.today() + timedelta(days=14)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("platform", choices=["airbnb", "vrbo"])
    ap.add_argument("--city", default="Nashville, TN")
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--checkin", default=start.isoformat())
    ap.add_argument("--checkout", default=(start + timedelta(days=5)).isoformat())
    ap.add_argument("--proxy", default=os.environ.get("VRBO_PROXY_URL"))
    ap.add_argument("--include-existing", action="store_true",
                    help="don't skip listings already in data/raw")
    args = ap.parse_args()

    skip = set() if args.include_existing else existing_ids(args.platform)
    fn = scrape_airbnb if args.platform == "airbnb" else scrape_vrbo
    rows = asyncio.run(fn(args, skip))

    scraped_at = datetime.now(timezone.utc)
    for r in rows:
        r.update(search_city=args.city, check_in=args.checkin, check_out=args.checkout,
                 scraped_at=scraped_at.isoformat(timespec="seconds"))
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out = RAW_DIR / f"dataset_{args.platform}_{scraped_at:%Y-%m-%d_%H-%M-%S}.json"
    out.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[{args.platform}] wrote {len(rows)} rows -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
