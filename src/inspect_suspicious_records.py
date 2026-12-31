
import csv
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from src.scrape import HEADERS


INPUT_FILE = Path(
    "data/raw/extraction_test.csv"
)

SUSPICIOUS_BRANDS = {"BAW"}
SUSPICIOUS_CONDITIONS = {"Brand New"}


def main():

    session = requests.Session()
    session.headers.update(HEADERS)

    with INPUT_FILE.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        records = list(csv.DictReader(file))

    suspicious = []

    for record in records:

        if (
            record["brand"] in SUSPICIOUS_BRANDS
            or record["condition"] in SUSPICIOUS_CONDITIONS
            or not record["engine_cc"]
            or not record["price_lkr"]
        ):
            suspicious.append(record)

    print("Suspicious records:", len(suspicious))

    for index, record in enumerate(suspicious, start=1):

        print("\n" + "=" * 65)
        print(f"RECORD {index}")
        print("=" * 65)

        print("Source:", record["source"])
        print("Brand:", record["brand"])
        print("Model:", record["model"])
        print("Fuel:", record["fuel_type"])
        print("Condition:", record["condition"])
        print("Engine CC:", record["engine_cc"])
        print("Price:", record["price_lkr"])

        try:

            response = session.get(
                record["listing_url"],
                timeout=(10, 60)
            )

            response.raise_for_status()

            soup = BeautifulSoup(
                response.text,
                "html.parser"
            )

            print("\nPAGE TITLE:")

            if soup.title:
                print(soup.title.get_text(" ", strip=True))

            print("\nHEADING:")

            if soup.h1:
                print(soup.h1.get_text(" ", strip=True))

            print("\nDETAIL INFORMATION:")

            if record["source"] == "riyasewana":

                for row in soup.select(".detail-row"):

                    label = row.select_one(".detail-label")
                    value = row.select_one(".detail-value")

                    if label and value:

                        print(
                            label.get_text(" ", strip=True),
                            "=>",
                            value.get_text(" ", strip=True)
                        )

            elif record["source"] == "ikman":

                for label in soup.select(".label--3oVZK"):

                    value = label.find_next_sibling(
                        class_="value--1lKHt"
                    )

                    if value:

                        print(
                            label.get_text(" ", strip=True),
                            "=>",
                            value.get_text(" ", strip=True)
                        )

        except requests.RequestException as error:

            print(
                "Could not inspect listing:",
                type(error).__name__,
                str(error)
            )

        time.sleep(5)


if __name__ == "__main__":
    main()
