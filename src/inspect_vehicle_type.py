import csv
import time
import requests

from pathlib import Path
from bs4 import BeautifulSoup

INPUT_FILE = Path("data/raw/extraction_test.csv")

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

KEYWORDS = [
    "body",
    "vehicle type",
    "vehicle category",
    "type",
    "category",
]


def inspect_ikman(soup):
    print("Source: ikman")

    labels = soup.select(".label--3oVZK")

    for label in labels:
        label_text = label.get_text(" ", strip=True)
        value_element = label.find_next_sibling(
            class_="value--1lKHt"
        )

        value = (
            value_element.get_text(" ", strip=True)
            if value_element else ""
        )

        if any(word in label_text.lower() for word in KEYWORDS):
            print(f"{label_text}: {value}")


def inspect_riyasewana(soup):
    print("Source: Riyasewana")

    rows = soup.select(".detail-row")

    for row in rows:
        label = row.select_one(".detail-label")
        value = row.select_one(".detail-value")

        if not label:
            continue

        label_text = label.get_text(" ", strip=True)
        value_text = (
            value.get_text(" ", strip=True)
            if value else ""
        )

        if any(word in label_text.lower() for word in KEYWORDS):
            print(f"{label_text}: {value_text}")


def main():
    with open(INPUT_FILE, "r", encoding="utf-8-sig") as file:
        records = list(csv.DictReader(file))

    for index, record in enumerate(records, start=1):
        source = record["source"]
        url = record["listing_url"]

        print("\n" + "=" * 65)
        print(f"RECORD {index}: {record.get('brand')} {record.get('model')}")
        print(f"URL: {url}")

        try:
            response = requests.get(
                url,
                headers=HEADERS,
                timeout=30
            )
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            if source == "ikman":
                inspect_ikman(soup)
            elif source == "riyasewana":
                inspect_riyasewana(soup)

            time.sleep(5)

        except requests.RequestException as error:
            print(f"Request failed: {error}")


if __name__ == "__main__":
    main()