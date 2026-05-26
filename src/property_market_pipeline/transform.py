from __future__ import annotations

import re
from datetime import datetime, timezone

import pandas as pd

NUMERIC_PATTERN = re.compile(r"[\d,.]+")


def transform_listings(raw_records: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(raw_records)
    if frame.empty:
        return _empty_frame()

    frame = frame.rename(columns=str.lower)
    frame["source_listing_id"] = frame.get("source_listing_id").fillna("")
    frame["source_url"] = frame["source_url"].astype(str)
    frame["listing_key"] = frame.apply(_listing_key, axis=1)
    frame["price"] = frame.get("price_text", "").map(parse_money)
    frame["area_sqm"] = frame.get("area_text", "").map(parse_number)
    frame["bedrooms"] = frame.get("bedrooms_text", "").map(parse_number).fillna(0).astype(int)
    frame["bathrooms"] = frame.get("bathrooms_text", "").map(parse_number).fillna(0).astype(int)
    frame["property_type"] = frame.get("property_type", "").fillna("Unknown").replace("", "Unknown")
    frame[["district", "city"]] = frame.get("location_text", "").apply(split_location).apply(pd.Series)
    frame["price_per_sqm"] = frame.apply(_price_per_sqm, axis=1)
    frame["scraped_at"] = pd.to_datetime(frame.get("scraped_at"), errors="coerce", utc=True)
    frame["scraped_at"] = frame["scraped_at"].fillna(pd.Timestamp(datetime.now(timezone.utc)))
    frame["title"] = frame.get("title", "").fillna("")

    output_columns = [
        "listing_key",
        "source_listing_id",
        "source_url",
        "title",
        "city",
        "district",
        "property_type",
        "price",
        "area_sqm",
        "bedrooms",
        "bathrooms",
        "price_per_sqm",
        "scraped_at",
    ]
    return (
        frame[output_columns]
        .dropna(subset=["source_url"])
        .drop_duplicates(subset=["listing_key"], keep="last")
        .reset_index(drop=True)
    )


def parse_money(value: object) -> float | None:
    if value is None or pd.isna(value):
        return None
    text = str(value).lower().replace(",", "")
    multiplier = 1
    if "million" in text or "m " in text:
        multiplier = 1_000_000
    elif "thousand" in text or "k " in text:
        multiplier = 1_000
    number = parse_number(text)
    return number * multiplier if number is not None else None


def parse_number(value: object) -> float | None:
    if value is None or pd.isna(value):
        return None
    match = NUMERIC_PATTERN.search(str(value))
    if not match:
        return None
    return float(match.group(0).replace(",", ""))


def split_location(value: object) -> tuple[str, str]:
    if value is None or pd.isna(value) or not str(value).strip():
        return ("Unknown", "Unknown")
    parts = [part.strip() for part in re.split(r",|-|،", str(value)) if part.strip()]
    if len(parts) == 1:
        return (parts[0], "Unknown")
    return (parts[0], parts[-1])


def _listing_key(row: pd.Series) -> str:
    listing_id = str(row.get("source_listing_id") or "").strip()
    if listing_id:
        return listing_id
    return str(row["source_url"]).strip().lower()


def _price_per_sqm(row: pd.Series) -> float | None:
    price = row.get("price")
    area_sqm = row.get("area_sqm")
    if price is None or pd.isna(price) or area_sqm is None or pd.isna(area_sqm) or area_sqm == 0:
        return None
    return round(float(price) / float(area_sqm), 2)


def _empty_frame() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "listing_key",
            "source_listing_id",
            "source_url",
            "title",
            "city",
            "district",
            "property_type",
            "price",
            "area_sqm",
            "bedrooms",
            "bathrooms",
            "price_per_sqm",
            "scraped_at",
        ]
    )
