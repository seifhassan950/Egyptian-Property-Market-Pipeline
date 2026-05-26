import pandas as pd

from property_market_pipeline.transform import parse_money, parse_number, split_location, transform_listings


def test_parse_money_handles_commas_and_multipliers():
    assert parse_money("EGP 2,500,000") == 2500000
    assert parse_money("3.5 million EGP") == 3500000


def test_parse_number_extracts_area_or_room_counts():
    assert parse_number("185 sqm") == 185
    assert parse_number("3 bedrooms") == 3


def test_split_location_extracts_district_and_city():
    assert split_location("New Cairo, Cairo") == ("New Cairo", "Cairo")
    assert split_location("Sheikh Zayed") == ("Sheikh Zayed", "Unknown")


def test_transform_listings_deduplicates_by_listing_id_and_calculates_price_per_sqm():
    raw = [
        {
            "source_listing_id": "12345",
            "source_url": "https://example.com/listing/12345",
            "title": "Apartment for sale",
            "location_text": "New Cairo, Cairo",
            "property_type": "Apartment",
            "price_text": "EGP 2,000,000",
            "area_text": "100 sqm",
            "bedrooms_text": "2",
            "bathrooms_text": "1",
            "scraped_at": "2026-05-26T00:00:00+00:00",
        },
        {
            "source_listing_id": "12345",
            "source_url": "https://example.com/listing/12345",
            "title": "Apartment for sale updated",
            "location_text": "New Cairo, Cairo",
            "property_type": "Apartment",
            "price_text": "EGP 2,100,000",
            "area_text": "100 sqm",
            "bedrooms_text": "2",
            "bathrooms_text": "1",
            "scraped_at": "2026-05-26T01:00:00+00:00",
        },
    ]

    transformed = transform_listings(raw)

    assert len(transformed) == 1
    assert transformed.loc[0, "price"] == 2100000
    assert transformed.loc[0, "price_per_sqm"] == 21000
    assert isinstance(transformed.loc[0, "scraped_at"], pd.Timestamp)
