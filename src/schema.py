
"""
Central dataset schema for the Sri Lanka Used Vehicle Price Estimator.
"""

# Vehicle attributes used by the ML model
FEATURE_COLUMNS = [
    "brand",
    "model",
    "year",
    "mileage_km",
    "engine_cc",
    "fuel_type",
    "transmission",
    "location",
    "condition",
]

# Target variable
TARGET_COLUMN = "price_lkr"

# Internal collection metadata
METADATA_COLUMNS = [
    "source",
    "listing_id",
    "collected_at",
    "listing_url",
]

# Complete raw dataset structure
ALL_COLUMNS = (
    FEATURE_COLUMNS
    + [TARGET_COLUMN]
    + METADATA_COLUMNS
)

# Expected data types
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
    "location",
    "condition",
]

# Permitted collection sources
ALLOWED_SOURCES = [
    "ikman",
    "riyasewana",
]
