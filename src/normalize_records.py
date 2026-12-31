
import csv
import re
from pathlib import Path


INPUT_FILE = Path(
    "data/raw/extraction_test.csv"
)

OUTPUT_FILE = Path(
    "data/processed/normalization_test.csv"
)


MISSING_VALUES = {
    "",
    "-",
    "none",
    "null",
    "n/a",
    "na",
    "not available",
}


BRAND_CANONICAL = {
    "bmw": "BMW",
    "byd": "BYD",
    "baw": "BAW",
    "mg": "MG",
    "vw": "Volkswagen",
}


FUEL_MAPPING = {
    "petrol": "Petrol",
    "gasoline": "Petrol",
    "diesel": "Diesel",
    "hybrid": "Hybrid",
    "petrol hybrid": "Petrol Hybrid",
    "diesel hybrid": "Diesel Hybrid",
    "electric": "Electric",
    "ev": "Electric",
}


TRANSMISSION_MAPPING = {
    "automatic": "Automatic",
    "auto": "Automatic",
    "tiptronic": "Automatic",
    "manual": "Manual",
    "cvt": "CVT",
    "dct": "DCT",
    "dual clutch": "DCT",
    "semi automatic": "Semi-Automatic",
    "semi-automatic": "Semi-Automatic",
}


CONDITION_MAPPING = {
    "used": "Used",
    "registered (used)": "Used",
    "registered": "Used",
    "reconditioned": "Reconditioned",
    "brand new": "Brand New",
    "new": "Brand New",
}


def clean_text(value):

    if value is None:
        return None

    value = str(value).strip()

    if value.lower() in MISSING_VALUES:
        return None

    # Remove repeated spaces.
    value = re.sub(r"\s+", " ", value)

    return value


def parse_number(value):

    value = clean_text(value)

    if value is None:
        return None

    # Remove thousands separators.
    value = value.replace(",", "")

    match = re.search(
        r"\d+(?:\.\d+)?",
        value
    )

    if not match:
        return None

    number = float(match.group())

    if number.is_integer():
        return int(number)

    return number


def normalize_engine_cc(value):

    value = clean_text(value)

    if value is None:
        return None

    number = parse_number(value)

    if number is None:
        return None

    # Recognize 1.5L, 1.5 L, 1.5 litre, etc.
    litre_pattern = (
        r"\d+(?:\.\d+)?\s*"
        r"(?:l|litre|liter|litres|liters)\b"
    )

    if re.search(litre_pattern, value.lower()):
        number *= 1000

    return int(round(number))

def normalize_mileage_km(value):

    value = clean_text(value)

    if value is None:
        return None, "Mileage is missing"

    number = parse_number(value)

    if number is None:
        return None, "Mileage could not be parsed"

    value_lower = value.lower()

    # Convert miles to kilometres.
    if re.search(r"\b(miles|mile|mi)\b", value_lower):

        mileage_km = number * 1.609344

        return int(round(mileage_km)), None

    # Explicit kilometre values.
    if re.search(r"\b(km|kilometre|kilometer|kilometres|kilometers)\b", value_lower):

        return int(round(number)), None

    # Legacy numeric-only values have no recoverable unit.
    return int(round(number)), "Mileage unit missing; assumed km"


def normalize_brand(value):

    value = clean_text(value)

    if value is None:
        return None

    return BRAND_CANONICAL.get(
        value.lower(),
        value.title()
    )


def normalize_model(value):

    # Keep the model description rather than aggressively
    # merging different trims and editions.
    return clean_text(value)


def normalize_fuel(value):

    value = clean_text(value)

    if value is None:
        return None

    key = value.lower()

    return FUEL_MAPPING.get(
        key,
        value.title()
    )


def normalize_transmission(value):

    value = clean_text(value)

    if value is None:
        return None

    key = value.lower()

    return TRANSMISSION_MAPPING.get(
        key,
        value.title()
    )


def normalize_condition(value):

    value = clean_text(value)

    if value is None:
        return None

    key = value.lower()

    return CONDITION_MAPPING.get(
        key,
        value.title()
    )


def normalize_location(value):

    value = clean_text(value)

    if value is None:
        return None

    # Standardize spacing and capitalization.
    # This does not infer or change the district.
    return value.title()


def normalize_record(record):

    result = record.copy()
    issues = []

    fuel = normalize_fuel(
        record.get("fuel_type")
    )

    raw_engine = (
        record.get("engine_raw")
        or record.get("engine_cc")
    )

    raw_mileage = (
        record.get("mileage_raw")
        or record.get("mileage_km")
    )

    normalized_engine = normalize_engine_cc(
        raw_engine
    )

    normalized_mileage, mileage_issue = normalize_mileage_km(
        raw_mileage
    )

    if mileage_issue:
        issues.append(mileage_issue)

    # Electric vehicles do not have conventional
    # internal-combustion engine displacement.
    if fuel == "Electric" and normalized_engine is not None:

        normalized_engine = None

        issues.append(
            "Electric vehicle: original engine_cc requires verification"
        )

    result.update({

        "normalized_brand": normalize_brand(
            record.get("brand")
        ),

        "normalized_model": normalize_model(
            record.get("model")
        ),

        "normalized_year": parse_number(
            record.get("year")
        ),

        "normalized_mileage_km": normalized_mileage,

        "normalized_engine_cc": normalized_engine,

        "normalized_fuel_type": fuel,

        "normalized_transmission": normalize_transmission(
            record.get("transmission")
        ),

        "normalized_city": normalize_location(
            record.get("city")
        ),

        "normalized_district": normalize_location(
            record.get("district")
        ),

        "normalized_condition": normalize_condition(
            record.get("condition")
        ),

        "normalized_price_lkr": parse_number(
            record.get("price_lkr")
        ),

        "normalization_issues": "; ".join(issues),

    })

    return result


def main():

    with INPUT_FILE.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        records = list(
            csv.DictReader(file)
        )

    normalized_records = [
        normalize_record(record)
        for record in records
    ]

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if normalized_records:

        fieldnames = list(
            normalized_records[0].keys()
        )

        with OUTPUT_FILE.open(
            "w",
            encoding="utf-8",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames
            )

            writer.writeheader()
            writer.writerows(normalized_records)

    print("\n" + "=" * 60)
    print("NORMALIZATION SUMMARY")
    print("=" * 60)

    print("Input records:", len(records))
    print("Normalized records:", len(normalized_records))

    for record in normalized_records:

        print("\n" + "-" * 45)

        print(
            record.get("normalized_brand"),
            record.get("normalized_model")
        )

        print(
            "Fuel:",
            record.get("normalized_fuel_type")
        )

        print(
            "Engine CC:",
            record.get("normalized_engine_cc")
        )

        print(
            "Transmission:",
            record.get("normalized_transmission")
        )

        print(
            "Price:",
            record.get("normalized_price_lkr")
        )

        if record.get("normalization_issues"):
            print(
                "Warning:",
                record["normalization_issues"]
            )

    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
