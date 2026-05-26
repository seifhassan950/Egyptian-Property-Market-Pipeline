CREATE TABLE IF NOT EXISTS dim_location (
    location_key BIGSERIAL PRIMARY KEY,
    city TEXT NOT NULL,
    district TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (city, district)
);

CREATE TABLE IF NOT EXISTS dim_property_type (
    property_type_key BIGSERIAL PRIMARY KEY,
    property_type TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS dim_listing (
    listing_key BIGSERIAL PRIMARY KEY,
    listing_natural_key TEXT NOT NULL UNIQUE,
    source_listing_id TEXT,
    source_url TEXT NOT NULL,
    title TEXT,
    bedrooms INTEGER,
    bathrooms INTEGER,
    area_sqm NUMERIC(12, 2),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS fact_price_history (
    price_history_key BIGSERIAL PRIMARY KEY,
    listing_key BIGINT NOT NULL REFERENCES dim_listing(listing_key),
    location_key BIGINT NOT NULL REFERENCES dim_location(location_key),
    property_type_key BIGINT NOT NULL REFERENCES dim_property_type(property_type_key),
    price NUMERIC(14, 2),
    price_per_sqm NUMERIC(14, 2),
    observed_at TIMESTAMPTZ NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (listing_key, observed_at)
);

CREATE INDEX IF NOT EXISTS idx_fact_price_history_observed_at
    ON fact_price_history (observed_at);

CREATE INDEX IF NOT EXISTS idx_fact_price_history_location_type
    ON fact_price_history (location_key, property_type_key);

CREATE INDEX IF NOT EXISTS idx_dim_listing_source_listing_id
    ON dim_listing (source_listing_id);
