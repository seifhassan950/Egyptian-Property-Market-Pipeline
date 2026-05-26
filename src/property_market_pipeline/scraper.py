from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from property_market_pipeline.config import settings

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class RawListing:
    source_listing_id: str | None
    source_url: str
    title: str | None
    location_text: str | None
    property_type: str | None
    price_text: str | None
    area_text: str | None
    bedrooms_text: str | None
    bathrooms_text: str | None
    scraped_at: str


class AqarmapScraper:
    def __init__(
        self,
        base_url: str = settings.aqarmap_base_url,
        pages: int = settings.scrape_pages,
        delay_seconds: float = settings.request_delay_seconds,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url
        self.pages = pages
        self.delay_seconds = delay_seconds
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": settings.user_agent})

    def scrape(self) -> list[RawListing]:
        listings: list[RawListing] = []
        for page_number in range(1, self.pages + 1):
            page_url = self._page_url(page_number)
            LOGGER.info("Scraping %s", page_url)
            html = self._get(page_url)
            page_listings = list(self._parse_page(html, page_url))
            listings.extend(page_listings)
            time.sleep(self.delay_seconds)
        return listings

    def _page_url(self, page_number: int) -> str:
        separator = "&" if "?" in self.base_url else "?"
        return f"{self.base_url}{separator}page={page_number}"

    def _get(self, url: str, attempts: int = 3) -> str:
        last_error: Exception | None = None
        for attempt in range(1, attempts + 1):
            try:
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response.text
            except requests.RequestException as exc:
                last_error = exc
                wait_seconds = attempt * 2
                LOGGER.warning("Request failed for %s; retrying in %ss", url, wait_seconds)
                time.sleep(wait_seconds)
        raise RuntimeError(f"Failed to fetch {url}") from last_error

    def _parse_page(self, html: str, page_url: str) -> Iterable[RawListing]:
        soup = BeautifulSoup(html, "html.parser")
        cards = soup.select("[data-testid*='listing'], .search-listing-card, .listing-card, article")
        if not cards:
            cards = soup.select("a[href*='/en/listing/'], a[href*='/listing/']")

        scraped_at = datetime.now(timezone.utc).isoformat()
        for card in cards:
            href_node = card if card.name == "a" else card.select_one("a[href]")
            href = href_node.get("href") if href_node else None
            if not href:
                continue

            source_url = urljoin(page_url, href)
            text = " ".join(card.get_text(" ", strip=True).split())
            source_listing_id = self._extract_listing_id(source_url)
            yield RawListing(
                source_listing_id=source_listing_id,
                source_url=source_url,
                title=self._first_text(card, ["h2", "h3", "[class*='title']", "[data-testid*='title']"]),
                location_text=self._first_text(card, ["[class*='location']", "[data-testid*='location']"]) or self._guess_location(text),
                property_type=self._first_text(card, ["[class*='type']", "[data-testid*='type']"]) or self._guess_property_type(text),
                price_text=self._first_text(card, ["[class*='price']", "[data-testid*='price']"]) or self._guess_price(text),
                area_text=self._first_text(card, ["[class*='area']", "[data-testid*='area']"]) or self._guess_area(text),
                bedrooms_text=self._first_text(card, ["[class*='bed']", "[data-testid*='bed']"]) or self._guess_feature(text, "bed"),
                bathrooms_text=self._first_text(card, ["[class*='bath']", "[data-testid*='bath']"]) or self._guess_feature(text, "bath"),
                scraped_at=scraped_at,
            )

    @staticmethod
    def _first_text(card: BeautifulSoup, selectors: list[str]) -> str | None:
        for selector in selectors:
            node = card.select_one(selector)
            if node:
                value = " ".join(node.get_text(" ", strip=True).split())
                if value:
                    return value
        return None

    @staticmethod
    def _extract_listing_id(url: str) -> str | None:
        match = re.search(r"(\d{5,})", url)
        return match.group(1) if match else None

    @staticmethod
    def _guess_price(text: str) -> str | None:
        match = re.search(r"((?:EGP|ج\.م|جنيه)?\s*[\d,]+(?:\.\d+)?)", text, flags=re.IGNORECASE)
        return match.group(1) if match else None

    @staticmethod
    def _guess_area(text: str) -> str | None:
        match = re.search(r"([\d,]+(?:\.\d+)?)\s*(?:m2|sqm|meter|meters|متر)", text, flags=re.IGNORECASE)
        return match.group(0) if match else None

    @staticmethod
    def _guess_feature(text: str, feature: str) -> str | None:
        match = re.search(rf"(\d+)\s*{feature}", text, flags=re.IGNORECASE)
        return match.group(1) if match else None

    @staticmethod
    def _guess_property_type(text: str) -> str | None:
        known_types = ["apartment", "villa", "duplex", "studio", "chalet", "townhouse", "penthouse"]
        lowered = text.lower()
        for property_type in known_types:
            if property_type in lowered:
                return property_type.title()
        return None

    @staticmethod
    def _guess_location(text: str) -> str | None:
        pieces = [piece.strip() for piece in re.split(r"\s+-\s+|\s+in\s+", text) if piece.strip()]
        return pieces[-1] if len(pieces) > 1 else None
