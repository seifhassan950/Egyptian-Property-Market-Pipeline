from __future__ import annotations

import logging
from dataclasses import asdict
from datetime import datetime, timezone

from property_market_pipeline.config import settings
from property_market_pipeline.db import get_engine
from property_market_pipeline.loader import load_to_warehouse
from property_market_pipeline.scraper import AqarmapScraper
from property_market_pipeline.transform import transform_listings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
LOGGER = logging.getLogger(__name__)


def run_pipeline() -> int:
    settings.raw_data_dir.mkdir(parents=True, exist_ok=True)
    settings.processed_data_dir.mkdir(parents=True, exist_ok=True)

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_records = [asdict(listing) for listing in AqarmapScraper().scrape()]
    transformed = transform_listings(raw_records)

    raw_path = settings.raw_data_dir / f"aqarmap_raw_{run_id}.json"
    processed_path = settings.processed_data_dir / f"property_listings_{run_id}.csv"
    transformed.to_csv(processed_path, index=False)

    # Keep raw records beside processed output so selector changes can be audited.
    import json

    raw_path.write_text(json.dumps(raw_records, ensure_ascii=False, indent=2), encoding="utf-8")

    load_to_warehouse(transformed, get_engine())
    LOGGER.info("Pipeline completed: raw=%s processed=%s rows=%s", raw_path, processed_path, len(transformed))
    return len(transformed)


if __name__ == "__main__":
    run_pipeline()
