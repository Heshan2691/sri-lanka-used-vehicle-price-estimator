
import csv
import time
from pathlib import Path

from src.scrape import extract_listing
from src.schema import ALL_COLUMNS


INPUT_FILE = Path(
    "data/raw/discovered_listing_urls.csv"
)

OUTPUT_FILE = Path(
    "data/raw/extraction_test.csv"
)

SAMPLES_PER_SOURCE = 5
REQUEST_DELAY_SECONDS = 5


def load_sample_urls():

    samples = {
        "ikman": [],
        "riyasewana": [],
    }

    with INPUT_FILE.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            source = row["source"]
            url = row["listing_url"]

            if (
                source in samples
                and len(samples[source]) < SAMPLES_PER_SOURCE
            ):
                samples[source].append(url)

    return samples


def save_records(records):

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=ALL_COLUMNS,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(records)


def main():

    samples = load_sample_urls()

    successful_records = []
    failed_count = 0

    for source, urls in samples.items():

        print("\n" + "=" * 60)
        print(f"TESTING {source.upper()}")
        print("=" * 60)

        for index, url in enumerate(urls, start=1):

            print(f"\nListing {index}/{len(urls)}")

            try:

                record = extract_listing(
                    source,
                    url
                )

                if not record:
                    print("No record returned.")
                    failed_count += 1
                    continue

                successful_records.append(record)

                # Do not print the private listing URL.
                for column in ALL_COLUMNS:

                    if column == "listing_url":
                        continue

                    print(
                        f"{column}: "
                        f"{record.get(column)}"
                    )

            except Exception as error:

                failed_count += 1

                print(
                    "Extraction failed:",
                    type(error).__name__,
                    str(error)
                )

            time.sleep(REQUEST_DELAY_SECONDS)

    save_records(successful_records)

    print("\n" + "=" * 60)
    print("BATCH EXTRACTION SUMMARY")
    print("=" * 60)

    print(
        "Successful extractions:",
        len(successful_records)
    )

    print("Failed extractions:", failed_count)

    print("Saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
