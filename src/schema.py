
"""
Central dataset schema for the Sri Lanka Used Vehicle Price Estimator.
"""

FEATURE_COLUMNS = [
    "brand",
    "model",
    "year",
    "mileage_km",
    "engine_cc",
    "fuel_type",
    "transmission",
    "body_type",
    "city",
    "district",
    "condition",
]

TARGET_COLUMN = "price_lkr"

METADATA_COLUMNS = [
    "source",
    "listing_id",
    "collected_at",
    "listing_url",
]

RAW_MEASUREMENT_COLUMNS = [
    "mileage_raw",
    "engine_raw",
]

ALL_COLUMNS = (
    FEATURE_COLUMNS
    + [TARGET_COLUMN]
    + RAW_MEASUREMENT_COLUMNS
    + METADATA_COLUMNS
)

NUMERIC_COLUMNS = [
    "year",
    "mileage_km",
    "engine_cc",
    "price_lkr",
]

CATEGORICAL_COLUMNS = [
    "brand",
    "model",
    "fuel_type",
    "transmission",
    "body_type",
    "city",
    "district",
    "condition",
]

ALLOWED_SOURCES = ["ikman"]
