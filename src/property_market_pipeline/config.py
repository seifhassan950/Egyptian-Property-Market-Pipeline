from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://property_user:property_pass@localhost:5432/property_market",
    )
    aqarmap_base_url: str = os.getenv(
        "AQARMAP_BASE_URL",
        "https://aqarmap.com.eg/en/for-sale/property-type/cairo/",
    )
    scrape_pages: int = int(os.getenv("SCRAPE_PAGES", "10"))
    request_delay_seconds: float = float(os.getenv("REQUEST_DELAY_SECONDS", "1.5"))
    raw_data_dir: Path = Path(os.getenv("RAW_DATA_DIR", "data/raw"))
    processed_data_dir: Path = Path(os.getenv("PROCESSED_DATA_DIR", "data/processed"))
    user_agent: str = os.getenv(
        "USER_AGENT",
        "Mozilla/5.0 (compatible; EgyptianPropertyMarketPipeline/1.0)",
    )


settings = Settings()
