
import csv
from pathlib import Path


INPUT_FILE = Path(
    "data/raw/extraction_test.csv"
)

OUTPUT_FILE = Path(
    "data/processed/validation_test.csv"
)

# Explicitly identified non-passenger vehicle examples.
# Expand this list only when the vehicle type is verified.
NON_PASSENGER_MODEL_KEYWORDS = [
    "2 stroke",
]

VALID_CONDITIONS = {
    "used",
    "reconditioned",
}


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

    condition = (
        record.get("condition") or ""
    ).strip().lower()

    fuel_type = (
        record.get("fuel_type") or ""
    ).strip().lower()

    price = record.get("price_lkr")
    engine_cc = record.get("engine_cc")

    # Rule 1: Only used vehicles are included.
    if condition not in VALID_CONDITIONS:

        issues.append("Not a used vehicle")
        status = "EXCLUDE"

    # Rule 2: Exclude known non-passenger vehicles.
    if is_non_passenger_vehicle(record):

        issues.append("Non-passenger vehicle")
        status = "EXCLUDE"

    # Rule 3: Price must be numeric for supervised training.
    if not price:

        issues.append("Missing advertised price")

        if status != "EXCLUDE":
            status = "EXCLUDE_FROM_TRAINING"

    # Rule 4: Electric vehicle engine capacity needs verification.
    if fuel_type == "electric" and engine_cc:

        issues.append(
            "Electric vehicle: verify engine_cc"
        )

        if status == "CANDIDATE":
            status = "REVIEW"

    # Rule 5: Identify missing important attributes.
    for column in ["brand", "model", "year"]:

        if not record.get(column):

            issues.append(
                f"Missing {column}"
            )

            if status == "CANDIDATE":
                status = "REVIEW"

    result = record.copy()

    result["validation_status"] = status
    result["validation_issues"] = "; ".join(issues)

    return result


def main():

    with INPUT_FILE.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        records = list(csv.DictReader(file))

    validated_records = [
        validate_record(record)
        for record in records
    ]

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = (
        list(validated_records[0].keys())
        if validated_records
        else []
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
        writer.writerows(validated_records)

    print("\n" + "=" * 55)
    print("VALIDATION SUMMARY")
    print("=" * 55)

    for status in [
        "CANDIDATE",
        "REVIEW",
        "EXCLUDE_FROM_TRAINING",
        "EXCLUDE",
    ]:

        count = sum(
            1 for record in validated_records
            if record["validation_status"] == status
        )

        print(f"{status}: {count}")

    print("\nIndividual records:")

    for index, record in enumerate(
        validated_records,
        start=1
    ):

        print(
            f"{index}. "
            f"{record['brand']} {record['model']} | "
            f"{record['validation_status']} | "
            f"{record['validation_issues'] or 'No issues'}"
        )

    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
