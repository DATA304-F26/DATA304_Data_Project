#!/usr/bin/env python3
"""Scrape every platform x city listed in config.yaml into data/raw/<platform>/.

    python scripts/scrape.py                          # use config.yaml
    python scripts/scrape.py --config my.yaml
    python scripts/scrape.py --city "Austin, TX" --max-listings 25 --platforms airbnb

Command-line options override the matching config value for this run only.
Vrbo needs VRBO_PROXY_URL (put it in .env, see .env.example); without it Vrbo is skipped.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_config, resolve, stay_dates  # noqa: E402


def load_dotenv_file(path: Path) -> None:
    """Minimal .env reader (KEY=value lines) so no extra package is needed."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", help="settings file (default: config.yaml)")
    ap.add_argument("--platforms", nargs="+", choices=["airbnb", "vrbo"])
    ap.add_argument("--city", action="append", dest="cities", help="repeat for several cities")
    ap.add_argument("--max-listings", type=int)
    ap.add_argument("--check-in", help="YYYY-MM-DD")
    ap.add_argument("--nights", type=int)
    ap.add_argument("--include-existing", action="store_true", default=None)
    args = ap.parse_args(argv)

    cfg = load_config(args.config)
    s = cfg["scrape"]
    for key, val in (("platforms", args.platforms), ("cities", args.cities), ("max_listings", args.max_listings),
                     ("check_in", args.check_in), ("nights", args.nights), ("include_existing", args.include_existing)):
        if val is not None:
            s[key] = val

    load_dotenv_file(resolve(".env"))
    proxy = os.environ.get("VRBO_PROXY_URL") or None

    # Imported here so cleaning-only runs don't need the scraping packages.
    from src.run_scrape import ScrapeJob, run_job

    check_in, check_out = stay_dates(s)
    raw_dir = resolve(cfg["paths"]["raw_dir"])
    print(f"Scraping {s['platforms']} for {len(s['cities'])} cities, up to {s['max_listings']} new listings each, "
          f"stay {check_in} -> {check_out}")

    failures = []
    for platform in s["platforms"]:
        if platform == "vrbo" and not proxy:
            print("[vrbo] skipped: VRBO_PROXY_URL is not set (see .env.example)")
            continue
        for city in s["cities"]:
            job = ScrapeJob(platform=platform, city=city, limit=int(s["max_listings"]), checkin=check_in,
                            checkout=check_out, adults=int(s["adults"]), room_types=s["airbnb_room_types"],
                            proxy=proxy, include_existing=bool(s["include_existing"]), raw_dir=raw_dir)
            try:
                run_job(job)
            except Exception as exc:  # keep going with the other cities
                print(f"[{platform}] {city}: FAILED - {exc}")
                failures.append(f"{platform}/{city}")
    if failures:
        print(f"Finished with {len(failures)} failed job(s): {failures}")
        return 1
    print("Scraping finished.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
