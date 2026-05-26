# Egyptian Property Market Pipeline

End-to-end ETL pipeline for Egyptian real-estate listings using Python, PostgreSQL, Apache Airflow, and Pandas.

The project scrapes property listings from Aqarmap-style search pages, cleans and deduplicates the weekly feed, and loads analytics-ready records into a PostgreSQL star schema for price and location trend analysis.

## What It Does

- Scrapes paginated property listings with retry logic, request throttling, and configurable user agent headers.
- Transforms raw listings into normalized analytical fields such as city, district, property type, area, bedrooms, bathrooms, listing price, and price per square meter.
- Deduplicates listings by source URL/listing ID and tracks price changes over time.
- Loads data into a PostgreSQL warehouse using a star schema:
  - `dim_location`
  - `dim_property_type`
  - `dim_listing`
  - `fact_price_history`
- Orchestrates daily runs with Apache Airflow and email failure alerts.
- Includes tests for the transformation and deduplication layer.

## Tech Stack

- Python 3.11
- PostgreSQL
- Apache Airflow
- Pandas
- BeautifulSoup
- SQLAlchemy
- Pytest

## Repository Layout

```text
.
├── dags/
│   └── egypt_property_market_dag.py
├── sql/
│   └── schema.sql
├── src/
│   └── property_market_pipeline/
│       ├── config.py
│       ├── db.py
│       ├── loader.py
│       ├── pipeline.py
│       ├── scraper.py
│       └── transform.py
├── tests/
│   └── test_transform.py
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Quick Start

1. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
```

2. Start PostgreSQL and Airflow:

```bash
docker compose up -d
```

3. Initialize the warehouse schema:

```bash
psql postgresql://property_user:property_pass@localhost:5432/property_market -f sql/schema.sql
```

4. Run the pipeline manually:

```bash
python -m property_market_pipeline.pipeline
```

5. Open Airflow:

```text
http://localhost:8080
```

Default local credentials:

```text
airflow / airflow
```

## Configuration

The pipeline is controlled through environment variables:

| Variable | Default |
| --- | --- |
| `DATABASE_URL` | `postgresql+psycopg2://property_user:property_pass@localhost:5432/property_market` |
| `AQARMAP_BASE_URL` | `https://aqarmap.com.eg/en/for-sale/property-type/cairo/` |
| `SCRAPE_PAGES` | `10` |
| `REQUEST_DELAY_SECONDS` | `1.5` |
| `RAW_DATA_DIR` | `data/raw` |
| `PROCESSED_DATA_DIR` | `data/processed` |

## Analytical Example

Average listing price per city and property type:

```sql
SELECT
    l.city,
    pt.property_type,
    AVG(f.price) AS avg_price,
    AVG(f.price_per_sqm) AS avg_price_per_sqm,
    COUNT(*) AS listings
FROM fact_price_history f
JOIN dim_location l ON f.location_key = l.location_key
JOIN dim_property_type pt ON f.property_type_key = pt.property_type_key
GROUP BY l.city, pt.property_type
ORDER BY avg_price_per_sqm DESC;
```

## Notes

Real-estate websites change HTML structure often. The scraper uses several selector fallbacks and stores raw HTML-derived records before transformation so selector fixes do not require changes to the warehouse layer.

Always review the target website's robots.txt and terms of service before increasing scrape volume.
