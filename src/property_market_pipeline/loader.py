from __future__ import annotations

import logging

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

LOGGER = logging.getLogger(__name__)


def load_to_warehouse(frame: pd.DataFrame, engine: Engine) -> None:
    if frame.empty:
        LOGGER.info("No listings to load")
        return

    with engine.begin() as connection:
        for row in frame.to_dict(orient="records"):
            location_key = connection.execute(
                text(
                    """
                    INSERT INTO dim_location (city, district)
                    VALUES (:city, :district)
                    ON CONFLICT (city, district)
                    DO UPDATE SET city = EXCLUDED.city
                    RETURNING location_key
                    """
                ),
                {"city": row["city"], "district": row["district"]},
            ).scalar_one()

            property_type_key = connection.execute(
                text(
                    """
                    INSERT INTO dim_property_type (property_type)
                    VALUES (:property_type)
                    ON CONFLICT (property_type)
                    DO UPDATE SET property_type = EXCLUDED.property_type
                    RETURNING property_type_key
                    """
                ),
                {"property_type": row["property_type"]},
            ).scalar_one()

            listing_key = connection.execute(
                text(
                    """
                    INSERT INTO dim_listing (
                        listing_natural_key,
                        source_listing_id,
                        source_url,
                        title,
                        bedrooms,
                        bathrooms,
                        area_sqm
                    )
                    VALUES (
                        :listing_key,
                        NULLIF(:source_listing_id, ''),
                        :source_url,
                        :title,
                        :bedrooms,
                        :bathrooms,
                        :area_sqm
                    )
                    ON CONFLICT (listing_natural_key)
                    DO UPDATE SET
                        source_url = EXCLUDED.source_url,
                        title = EXCLUDED.title,
                        bedrooms = EXCLUDED.bedrooms,
                        bathrooms = EXCLUDED.bathrooms,
                        area_sqm = EXCLUDED.area_sqm,
                        updated_at = NOW()
                    RETURNING listing_key
                    """
                ),
                row,
            ).scalar_one()

            connection.execute(
                text(
                    """
                    INSERT INTO fact_price_history (
                        listing_key,
                        location_key,
                        property_type_key,
                        price,
                        price_per_sqm,
                        observed_at
                    )
                    VALUES (
                        :listing_key,
                        :location_key,
                        :property_type_key,
                        :price,
                        :price_per_sqm,
                        :observed_at
                    )
                    ON CONFLICT (listing_key, observed_at)
                    DO UPDATE SET
                        location_key = EXCLUDED.location_key,
                        property_type_key = EXCLUDED.property_type_key,
                        price = EXCLUDED.price,
                        price_per_sqm = EXCLUDED.price_per_sqm
                    """
                ),
                {
                    "listing_key": listing_key,
                    "location_key": location_key,
                    "property_type_key": property_type_key,
                    "price": row["price"],
                    "price_per_sqm": row["price_per_sqm"],
                    "observed_at": row["scraped_at"],
                },
            )

    LOGGER.info("Loaded %s listings into warehouse", len(frame))
