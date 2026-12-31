
import csv
import re
from pathlib import Path
from datetime import datetime


INPUT_FILE = Path("data/raw/extraction_test.csv")
OUTPUT_FILE = Path("data/processed/validation_test.csv")

MIN_VEHICLE_YEAR = 1980
MAX_VEHICLE_YEAR = datetime.now().year + 1

MIN_ENGINE_CC = 300
MAX_ENGINE_CC = 8000

MAX_MILEAGE_KM = 1_000_000

VALID_CONDITIONS = {
    "used",
    "reconditioned",
}

NEW_CONDITIONS = {
    "brand new",
    "new",
}

VALID_PASSENGER_BODY_TYPES = {
    "saloon",
    "sedan",
    "hatchback",
    "suv",
    "suv / 4x4",
    "suv/4x4",
    "crossover",
    "coupe",
    "coupe/sports",
    "coupé/sports",
    "convertible",
    "station wagon",
    "wagon",
    "estate",
    "mpv",
    "minivan",
}

VALID_FUELS = {
    "petrol",
    "gasoline",
    "diesel",
    "hybrid",
    "petrol hybrid",
    "diesel hybrid",
    "electric",
    "ev",
    "lpg",
    "cng",
}

VALID_TRANSMISSIONS = {
    "automatic",
    "auto",
    "tiptronic",
    "manual",
    "cvt",
    "dct",
    "dual clutch",
    "semi automatic",
    "semi-automatic",
}

NON_PASSENGER_MODEL_KEYWORDS = {
    "2 stroke",
    "three wheeler",
    "three-wheeler",
    "three wheel",
    "tricycle",
    "tuk tuk",
    "tuk-tuk",
}


def is_missing(value):
    """Check whether a value is missing."""

    if value is None:
        return True

    return str(value).strip().lower() in {
        "",
        "-",
        "none",
        "null",
        "n/a",
        "na",
        "nan",
    }


def parse_numeric_value(value):
    """Parse a numeric value without silently accepting invalid text."""

    if is_missing(value):
        return None

    text = str(value).strip().replace(",", "")

    if not re.fullmatch(r"-?\d+(?:\.\d+)?", text):
        return None

    number = float(text)

    if number.is_integer():
        return int(number)

    return number


def parse_engine_capacity(value):
    """Parse engine capacity and return cubic centimetres (cc)."""

    if is_missing(value):
        return None

    text = str(value).strip().lower().replace(",", "")

    match = re.fullmatch(
        r"(-?\d+(?:\.\d+)?)\s*(cc|cm3|cm³|l|litre|liter|litres|liters)?",
        text,
    )

    if not match:
        return None

    number = float(match.group(1))
    unit = match.group(2)

    if unit in {"l", "litre", "liter", "litres", "liters"}:
        number *= 1000

    if number.is_integer():
        return int(number)

    return number


def parse_mileage_km(record):
    """
    Return mileage in kilometres.

    Prefer the normalized value when available.
    Otherwise, convert the raw value when its unit is known.
    """

    normalized_value = record.get("normalized_mileage_km")

    if not is_missing(normalized_value):

        mileage = parse_numeric_value(normalized_value)

        if mileage is not None:
            return mileage, None

    raw_value = record.get("mileage_raw")

    if is_missing(raw_value):
        raw_value = record.get("mileage_km")

    if is_missing(raw_value):
        return None, "Missing mileage"

    text = str(raw_value).strip().lower().replace(",", "")

    match = re.search(r"-?\d+(?:\.\d+)?", text)

    if not match:
        return None, "Mileage could not be parsed"

    mileage = float(match.group())

    if mileage.is_integer():
        mileage = int(mileage)

    if re.search(r"\b(miles|mile|mi)\b", text):
        mileage = round(mileage * 1.609344)
        return mileage, "Mileage converted from miles to kilometres"

    if re.search(r"\b(km|kilometres|kilometers|kilometre|kilometer)\b", text):
        return mileage, None

    return mileage, "Mileage unit missing; assumed kilometres"


def is_non_passenger_vehicle(record):
    brand = (record.get("brand") or "").strip().lower()
    model = (record.get("model") or "").strip().lower()

    combined = f"{brand} {model}"

    return any(
        keyword in combined
        for keyword in NON_PASSENGER_MODEL_KEYWORDS
    )


def validate_record(record):

    issues = []
    status = "CANDIDATE"

    def add_issue(message, new_status):
        nonlocal status

        issues.append(message)

        priority = {
            "CANDIDATE": 0,
            "REVIEW": 1,
            "EXCLUDE_FROM_TRAINING": 2,
            "EXCLUDE": 3,
        }

        if priority[new_status] > priority[status]:
            status = new_status

    # --------------------------------------------------
    # 1. Vehicle condition
    # --------------------------------------------------

    condition = (
        record.get("condition") or ""
    ).strip().lower()

    if condition in NEW_CONDITIONS:
        add_issue(
            "Brand-new vehicle is outside the used-car project scope",
            "EXCLUDE",
        )

    elif condition not in VALID_CONDITIONS:
        add_issue(
            "Missing or unrecognized vehicle condition",
            "REVIEW",
        )

    # --------------------------------------------------
    # 2. Passenger-car classification
    # --------------------------------------------------

    if is_non_passenger_vehicle(record):
        add_issue(
            "Verified non-passenger vehicle keyword",
            "EXCLUDE",
        )

    body_type = (
        record.get("normalized_body_type")
        or record.get("body_type")
        or ""
    ).strip().lower()

    if not body_type:
        add_issue(
            "Missing body type; passenger-car category requires review",
            "REVIEW",
        )

    elif body_type not in VALID_PASSENGER_BODY_TYPES:
        add_issue(
            f"Unrecognized or unsupported body type: {body_type}",
            "REVIEW",
        )

    # --------------------------------------------------
    # 3. Required identity fields
    # --------------------------------------------------

    for column in ["brand", "model"]:

        if is_missing(record.get(column)):
            add_issue(f"Missing {column}", "REVIEW")

    # --------------------------------------------------
    # 4. Vehicle year
    # --------------------------------------------------

    year = parse_numeric_value(record.get("year"))

    if year is None:
        add_issue("Missing or invalid vehicle year", "REVIEW")

    elif not float(year).is_integer():
        add_issue("Vehicle year is not an integer", "REVIEW")

    elif not MIN_VEHICLE_YEAR <= year <= MAX_VEHICLE_YEAR:
        add_issue(
            f"Vehicle year outside expected range "
            f"({MIN_VEHICLE_YEAR}-{MAX_VEHICLE_YEAR})",
            "REVIEW",
        )

    # --------------------------------------------------
    # 5. Mileage
    # --------------------------------------------------

    mileage, mileage_note = parse_mileage_km(record)

    if mileage_note:
        add_issue(mileage_note, "REVIEW")

    if mileage is not None:

        if mileage < 0:
            add_issue("Negative mileage", "REVIEW")

        elif mileage > MAX_MILEAGE_KM:
            add_issue("Mileage exceeds expected range", "REVIEW")

        elif mileage == 0 and condition in VALID_CONDITIONS:
            add_issue(
                "Zero mileage on a used or reconditioned vehicle; verify listing",
                "REVIEW",
            )

    # --------------------------------------------------
    # 6. Engine capacity
    # --------------------------------------------------

    fuel = (
        record.get("normalized_fuel_type")
        or record.get("fuel_type")
        or ""
    ).strip().lower()

    engine_value = (
        record.get("normalized_engine_cc")
        or record.get("engine_raw")
        or record.get("engine_cc")
    )

    engine_cc = parse_engine_capacity(engine_value)

    if fuel in {"electric", "ev"}:

        if not is_missing(engine_value):
            add_issue(
                "Electric vehicle has a reported engine capacity; verify it",
                "REVIEW",
            )

    elif is_missing(engine_value):
        add_issue("Missing engine capacity", "REVIEW")

    elif engine_cc is None:
        add_issue("Engine capacity could not be parsed", "REVIEW")

    elif not MIN_ENGINE_CC <= engine_cc <= MAX_ENGINE_CC:
        add_issue(
            "Engine capacity outside expected passenger-car range",
            "REVIEW",
        )

    # --------------------------------------------------
    # 7. Fuel type
    # --------------------------------------------------

    if fuel not in VALID_FUELS:
        add_issue(
            "Missing or unrecognized fuel type",
            "REVIEW",
        )

    # --------------------------------------------------
    # 8. Transmission
    # --------------------------------------------------

    transmission = (
        record.get("normalized_transmission")
        or record.get("transmission")
        or ""
    ).strip().lower()

    if transmission not in VALID_TRANSMISSIONS:
        add_issue(
            "Missing or unrecognized transmission",
            "REVIEW",
        )

    # --------------------------------------------------
    # 9. Advertised price
    # --------------------------------------------------

    price = parse_numeric_value(
        record.get("normalized_price_lkr")
        or record.get("price_lkr")
    )

    if price is None or price <= 0:
        add_issue(
            "Missing or invalid advertised price; cannot train",
            "EXCLUDE_FROM_TRAINING",
        )

    # --------------------------------------------------
    # Final result
    # --------------------------------------------------

    result = record.copy()

    result["validation_status"] = status
    result["validation_issues"] = "; ".join(issues)

    # Store the mileage used during validation in km.
    result["validated_mileage_km"] = mileage

    return result


def main():

    with INPUT_FILE.open(
        "r",
        encoding="utf-8",
        newline="",
    ) as file:

        records = list(csv.DictReader(file))

    validated_records = [
        validate_record(record)
        for record in records
    ]

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    fieldnames = (
        list(validated_records[0].keys())
        if validated_records
        else ["validation_status", "validation_issues"]
    )

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(validated_records)

    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)

    for validation_status in [
        "CANDIDATE",
        "REVIEW",
        "EXCLUDE_FROM_TRAINING",
        "EXCLUDE",
    ]:

        count = sum(
            1
            for record in validated_records
            if record["validation_status"] == validation_status
        )

        print(f"{validation_status}: {count}")

    print("\nIndividual records:")

    for index, record in enumerate(validated_records, start=1):

        print(
            f"{index}. "
            f"{record.get('brand')} {record.get('model')} | "
            f"{record['validation_status']} | "
            f"{record['validation_issues'] or 'No issues'}"
        )

    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
