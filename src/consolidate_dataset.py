
import pandas as pd
from pathlib import Path


BATCH_FILES = [
    Path("data/processed/prepared_batch_01.csv"),
    Path("data/processed/prepared_batch_02.csv"),
]

OUTPUT_FILE = Path("data/processed/prepared_all.csv")

CANDIDATES_FILE = Path(
    "data/processed/training_candidates_all.csv"
)


def main():

    frames = []

    for file_path in BATCH_FILES:

        if not file_path.exists():
            raise FileNotFoundError(file_path)

        df = pd.read_csv(file_path)

        print(f"{file_path.name}: {len(df)} records")

        frames.append(df)

    combined = pd.concat(
        frames,
        ignore_index=True
    )

    print("\n" + "=" * 55)
    print("CONSOLIDATED DATASET")
    print("=" * 55)

    print("Total records:", len(combined))

    # Check duplicate listing URLs.
    duplicate_urls = combined[
        combined["listing_url"].duplicated(keep=False)
    ]

    print("Duplicate listing URLs:", len(duplicate_urls))

    # Check duplicate listing IDs.
    duplicate_ids = combined[
        combined["listing_id"].duplicated(keep=False)
    ]

    print("Duplicate listing IDs:", len(duplicate_ids))

    if not duplicate_urls.empty:
        print("\nDuplicate URLs:")
        print(
            duplicate_urls[
                ["listing_url", "brand", "model"]
            ].to_string(index=False)
        )

        raise ValueError(
            "Duplicate listing URLs found. Resolve before continuing."
        )

    if not duplicate_ids.empty:
        raise ValueError(
            "Duplicate listing IDs found. Resolve before continuing."
        )

    # Save the complete prepared dataset.
    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    combined.to_csv(
        OUTPUT_FILE,
        index=False
    )

    # Select preliminary training candidates.
    candidates = combined[
        combined["validation_status"] == "CANDIDATE"
    ].copy()

    candidates.to_csv(
        CANDIDATES_FILE,
        index=False
    )

    print("\nValidation status:")
    print(
        combined["validation_status"]
        .value_counts()
        .to_string()
    )

    print("\nInitial training candidates:", len(candidates))

    print("\nOutput files:")
    print(OUTPUT_FILE)
    print(CANDIDATES_FILE)


if __name__ == "__main__":
    main()
