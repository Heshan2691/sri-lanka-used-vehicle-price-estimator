
import csv
from pathlib import Path

from src.normalize_records import normalize_record
from src.validate_records import validate_record


INPUT_FILE = Path("data/raw/ikman_extraction_batch_02.csv")

PROCESSED_FILE = Path("data/processed/prepared_batch_02.csv")

TRAINING_FILE = Path("data/processed/training_candidates_batch_02.csv")


def save_csv(records, output_file):
    """Save records to a CSV file."""

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if not records:
        print("No records to save:", output_file)
        return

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

    # Step 1: Read raw extracted records.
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

        # Step 2: Normalize the extracted attributes.
        normalized_record = normalize_record(
            raw_record
        )

        # Step 3: Combine raw and normalized values.
        combined_record = {
            **raw_record,
            **normalized_record,
        }

        # Step 4: Validate using both raw and normalized data.
        validated_record = validate_record(
            combined_record
        )

        
        # Step 5: Preserve all data and validation results.
        prepared_record = {
            **combined_record,

            "validation_status":
                validated_record["validation_status"],

            "validation_issues":
                validated_record["validation_issues"],

            "validated_mileage_km":
                validated_record["validated_mileage_km"],
        }

        prepared_records.append(prepared_record)

    # Dataset integrity checks
    assert len(prepared_records) == len(raw_records), (
        "Prepared record count does not match raw record count."
    )

    listing_urls = [
        record["listing_url"]
        for record in prepared_records
    ]

    assert len(listing_urls) == len(set(listing_urls)), (
        "Duplicate listing URLs detected in prepared records."
    )

    listing_ids = [
        record["listing_id"]
        for record in prepared_records
    ]

    assert len(listing_ids) == len(set(listing_ids)), (
        "Duplicate listing IDs detected in prepared records."
    )

    print("\nDataset integrity checks: PASSED")

    # Step 6: Save all records for auditing.
    save_csv(
        prepared_records,
        PROCESSED_FILE
    )

    # Step 7: Select initial training candidates.
    training_candidates = [
        record
        for record in prepared_records
        if (
            record["validation_status"] == "CANDIDATE"
            and record["normalized_price_lkr"] is not None
            and record["normalized_price_lkr"] > 0
            and record["validated_mileage_km"] is not None
        )
    ]

    save_csv(
        training_candidates,
        TRAINING_FILE
    )

    # Step 8: Print summary.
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
        "\nNote: Candidates still require final "
        "dataset-level quality checks before model training."
    )


if __name__ == "__main__":
    main()
