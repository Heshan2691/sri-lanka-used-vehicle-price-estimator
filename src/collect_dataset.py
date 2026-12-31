
import csv
import time
from pathlib import Path

from src.schema import ALL_COLUMNS
from src.scrape import extract_listing


INPUT_FILE = Path(
    "data/raw/discovered_listing_urls_batch_02.csv"
)

PREVIOUS_INPUT_FILE = Path(
    "data/raw/discovered_listing_urls.csv"
)

OUTPUT_FILE = Path(
    "data/raw/ikman_extraction_batch_02.csv"
)

FAILURE_FILE = Path(
    "data/raw/ikman_extraction_failures_batch_02.csv"
)

MAX_LISTINGS = 194

REQUEST_DELAY_SECONDS = 5


def load_listing_urls():
    """Load new, unique ikman URLs not collected in Batch 01."""

    previous_urls = set()

    with PREVIOUS_INPUT_FILE.open(
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            if row.get("source") != "ikman":
                continue

            url = row.get("listing_url", "").strip()

            if url:
                previous_urls.add(url)

    urls = []
    seen_urls = set()

    with INPUT_FILE.open(
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            if row.get("source") != "ikman":
                continue

            url = row.get("listing_url", "").strip()

            if (
                url
                and url not in previous_urls
                and url not in seen_urls
            ):
                urls.append(url)
                seen_urls.add(url)

    return urls


def save_records(records):
    """Save extracted records to CSV."""

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=ALL_COLUMNS
        )

        writer.writeheader()
        writer.writerows(records)


def save_failures(failures):
    """Save failed listing URLs."""

    FAILURE_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with FAILURE_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=["listing_url", "error"]
        )

        writer.writeheader()
        writer.writerows(failures)


def main():

    urls = load_listing_urls()

    selected_urls = urls[:MAX_LISTINGS]

    print("=" * 60)
    print("IKMAN BATCH 02 EXTRACTION")
    print("=" * 60)

    print("New unique listing URLs:", len(urls))
    print("Selected for extraction:", len(selected_urls))

    records = []
    failures = []

    for index, url in enumerate(
        selected_urls,
        start=1
    ):

        print(f"\nListing {index}/{len(selected_urls)}")
        print(url)

        try:

            record = extract_listing(
                "ikman",
                url
            )

            records.append(record)

            print("Brand:", record.get("brand"))
            print("Model:", record.get("model"))
            print("Year:", record.get("year"))
            print("Body type:", record.get("body_type"))
            print("Mileage:", record.get("mileage_km"))
            print("Engine:", record.get("engine_cc"))
            print("Price:", record.get("price_lkr"))

        except Exception as error:

            print("Extraction failed:", error)

            failures.append({
                "listing_url": url,
                "error": str(error)
            })

        # Save progress after every listing.
        save_records(records)
        save_failures(failures)

        if index < len(selected_urls):
            time.sleep(REQUEST_DELAY_SECONDS)

    print("\n" + "=" * 60)
    print("BATCH 02 EXTRACTION SUMMARY")
    print("=" * 60)

    print("Selected:", len(selected_urls))
    print("Successful:", len(records))
    print("Failed:", len(failures))

    print("Extracted records:", OUTPUT_FILE)
    print("Failed URLs:", FAILURE_FILE)


if __name__ == "__main__":
    main()
