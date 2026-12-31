
import csv
from pathlib import Path

from src.normalize_records import normalize_record
from src.validate_records import validate_record


INPUT_FILE = Path(
    "data/raw/extraction_test.csv"
)

PROCESSED_FILE = Path(
    "data/processed/prepared_test.csv"
)

TRAINING_FILE = Path(
    "data/processed/training_candidates_test.csv"
)


def save_csv(records, output_file):

    if not records:
        print("No records to save:", output_file)
        return

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = list(records[0].keys())

    with output_file.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(records)


def main():

    with INPUT_FILE.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        raw_records = list(
            csv.DictReader(file)
        )

    prepared_records = []

    for raw_record in raw_records:

        # Step 1: Validate original extracted data.
        validated_record = validate_record(
            raw_record
        )

        # Step 2: Normalize extracted attributes.
        normalized_record = normalize_record(
            raw_record
        )

        # Step 3: Combine both outputs.
        prepared_record = {
            **normalized_record,

            "validation_status":
                validated_record["validation_status"],

            "validation_issues":
                validated_record["validation_issues"],
        }

        prepared_records.append(
            prepared_record
        )

    # Save every processed record, including exclusions.
    save_csv(
        prepared_records,
        PROCESSED_FILE
    )

    # Only initial candidates with valid positive prices.
    training_candidates = [
        record
        for record in prepared_records
        if (
            record["validation_status"] == "CANDIDATE"
            and record["normalized_price_lkr"] is not None
            and record["normalized_price_lkr"] > 0
        )
    ]

    save_csv(
        training_candidates,
        TRAINING_FILE
    )

    print("\n" + "=" * 60)
    print("DATA PREPARATION SUMMARY")
    print("=" * 60)

    print("Raw records:", len(raw_records))
    print("Prepared records:", len(prepared_records))

    print("\nValidation status:")

    for status in [
        "CANDIDATE",
        "REVIEW",
        "EXCLUDE_FROM_TRAINING",
        "EXCLUDE",
    ]:

        count = sum(
            1
            for record in prepared_records
            if record["validation_status"] == status
        )

        print(f"{status}: {count}")

    print(
        "\nInitial training candidates:",
        len(training_candidates)
    )

    print("\nOutput files:")
    print(PROCESSED_FILE)
    print(TRAINING_FILE)

    print(
        "\nNote: Initial candidates still require "
        "final passenger-car and data-quality verification."
    )


if __name__ == "__main__":
    main()
