
import re
import time
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
import hashlib

from src.schema import ALL_COLUMNS

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; VehiclePriceResearch/1.0)"
}

session = requests.Session()
session.headers.update(HEADERS)

SAMPLE_LISTINGS = {
    "ikman": (
        "https://ikman.lk/en/ad/"
        "toyota-passo-kgc30-2010-for-sale-colombo-1"
    ),
    "riyasewana": (
        "https://riyasewana.com/buy/"
        "toyota-vitz-scp90-sale-kandy-12895805"
    ),
}


def extract_number(value):
    """Extract an integer from a value containing commas and units."""

    if not value:
        return None

    match = re.search(r"\d[\d,]*", str(value))

    if not match:
        return None

    return int(match.group().replace(",", ""))


def extract_price(value):
    """Extract an advertised LKR price, or None if not numeric."""

    if not value:
        return None

    value = value.strip()

    # Negotiable or other non-numeric prices are not model targets.
    if not re.search(r"\d", value):
        return None

    return extract_number(value)


def normalize_condition(value):
    if not value:
        return None

    value = value.strip().lower()

    if "used" in value or "registered" in value:
        return "Used"

    if "reconditioned" in value:
        return "Reconditioned"

    if "brand new" in value or value == "new":
        return "Brand New"

    return value.title()


def normalize_transmission(value):
    if not value:
        return None

    value = value.strip().lower()

    if "automatic" in value:
        return "Automatic"

    if "manual" in value:
        return "Manual"

    return value.title()


def normalize_fuel(value):
    if not value:
        return None

    value = value.strip().lower()

    if "petrol" in value:
        return "Petrol"

    if "diesel" in value:
        return "Diesel"

    if "hybrid" in value:
        return "Hybrid"

    if "electric" in value:
        return "Electric"

    return value.title()



def parse_ikman(soup, url):
    record = {column: None for column in ALL_COLUMNS}
    record["source"] = "ikman"
    record["listing_url"] = url

    title = soup.select_one("h1")
    if title:
        record["model"] = title.get_text(" ", strip=True)

    price_element = soup.select_one(".price-section--3xCm3")
    if price_element:
        record["price_lkr"] = extract_price(
            price_element.get_text(" ", strip=True)
        )

    for label in soup.select("div.label--3oVZK"):
        key = label.get_text(" ", strip=True).lower().replace(":", "")
        value_element = label.find_next_sibling()

        if not value_element:
            continue

        value = value_element.get_text(" ", strip=True)

        if key == "brand":
            record["brand"] = value
        elif key == "model":
            record["model"] = value
        elif key == "year":
            record["year"] = extract_number(value)
        elif key == "condition":
            record["condition"] = normalize_condition(value)
        elif key == "transmission":
            record["transmission"] = normalize_transmission(value)
        elif key == "fuel":
            record["fuel_type"] = normalize_fuel(value)
        elif key == "engine":
            record["engine_raw"] = value
            record["engine_cc"] = extract_number(value)
        elif key == "mileage":
            record["mileage_raw"] = value
            record["mileage_km"] = extract_number(value)
        elif key == "body":
            record["body_type"] = value


    # Extract city and district from location links.
    city_element = soup.select_one(
        'a[data-testid="subtitle-sublocation-link"]'
    )

    district_element = soup.select_one(
        'a[data-testid="subtitle-parentlocation-link"]'
    )

    if city_element:
        record["city"] = city_element.get_text(" ", strip=True).strip(" ,")

    if district_element:
        record["district"] = district_element.get_text(
            " ", strip=True
        ).strip(" ,")
    # Extract location from the listing page.
    # We will identify the correct selector after inspecting the page.
    return record


def parse_riyasewana(soup, url):
    record = {column: None for column in ALL_COLUMNS}
    record["source"] = "riyasewana"
    record["listing_url"] = url

    for row in soup.select(".detail-row"):
        label = row.select_one(".detail-label")
        value = row.select_one(".detail-value")

        if not label or not value:
            continue

        key = label.get_text(" ", strip=True).lower()
        text = value.get_text(" ", strip=True)

        if key == "make":
            record["brand"] = text
        elif key == "model":
            record["model"] = text
        elif key == "year":
            record["year"] = extract_number(text)
        elif key == "mileage":
            record["mileage_raw"] = text
            record["mileage_km"] = extract_number(text)
        elif key == "location":
            record["city"] = text
        elif key in {"gear", "transmission"}:
            record["transmission"] = normalize_transmission(text)
        elif key == "fuel type":
            record["fuel_type"] = normalize_fuel(text)
        elif key == "engine (cc)":
            record["engine_raw"] = text
            record["engine_cc"] = extract_number(text)
        elif key == "condition":
            record["condition"] = normalize_condition(text)

    price_element = soup.select_one(".price-amount")
    if price_element:
        record["price_lkr"] = extract_price(
            price_element.get_text(" ", strip=True)
        )

    return record




def extract_listing(source, url):
    response = session.get(url, timeout=(10, 60))
    response.raise_for_status()

    requested_url = url.split("?")[0].rstrip("/")
    final_url = response.url.split("?")[0].rstrip("/")

    if requested_url != final_url:
        raise ValueError(
            f"Listing redirected to a different URL: {final_url}"
        )

    soup = BeautifulSoup(response.text, "html.parser")

    if source == "ikman":
        record = parse_ikman(soup, url)
    elif source == "riyasewana":
        record = parse_riyasewana(soup, url)
    else:
        raise ValueError(f"Unknown source: {source}")

    # Generate a stable ID from the source and listing URL.
    unique_value = f"{source}:{url}"

    record["listing_id"] = hashlib.sha256(
        unique_value.encode("utf-8")
    ).hexdigest()[:16]

    # Record the collection time in UTC.
    record["collected_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    return record



def main():
    for source, url in SAMPLE_LISTINGS.items():

        print("\n" + "=" * 60)
        print("SOURCE:", source)
        print("=" * 60)

        try:
            record = extract_listing(source, url)

            for key, value in record.items():
                if key == "listing_url":
                    print(f"{key}: [PRIVATE LISTING REFERENCE]")
                else:
                    print(f"{key}: {value}")

        except requests.RequestException as error:
            print("Request failed:", error)

        time.sleep(5)


if __name__ == "__main__":
    main()
