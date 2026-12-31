
import json
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

SAMPLE_LISTINGS = {
    "riyasewana": (
        "https://riyasewana.com/buy/"
        "toyota-vitz-scp90-sale-kandy-12895805"
    ),
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; VehiclePriceResearch/1.0)"
}

# Only display vehicle-related fields.
SAFE_FIELDS = {
    "name", "brand", "model", "price", "pricecurrency",
    "mileagefromodometer", "vehiclemodeldate",
    "fueltype", "vehicletransmission", "vehicleengine",
    "itemcondition", "category", "description"
}

SENSITIVE_TERMS = {
    "phone", "telephone", "email", "contact",
    "seller", "owner", "address", "person"
}


def inspect_jsonld(data):
    """Display selected vehicle-related JSON-LD fields."""

    if isinstance(data, list):
        for item in data:
            inspect_jsonld(item)

    elif isinstance(data, dict):
        for key, value in data.items():
            normalized_key = key.lower().replace("_", "")

            if any(term in normalized_key for term in SENSITIVE_TERMS):
                continue

            if normalized_key in SAFE_FIELDS:
                if isinstance(value, (str, int, float)):
                    print(f"{key}: {str(value)[:200]}")

                elif isinstance(value, dict):
                    print(f"{key}: {list(value.keys())}")

            if isinstance(value, (dict, list)):
                inspect_jsonld(value)


def inspect_listing(source, url):
    print("\n" + "=" * 65)
    print(f"SOURCE: {source}")
    print("=" * 65)

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=20
        )

        print("HTTP Status:", response.status_code)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        print("\nPAGE TITLE:")
        print(soup.title.get_text(strip=True) if soup.title else "N/A")

        print("\nHEADINGS:")
        for heading in soup.find_all(["h1", "h2", "h3"])[:15]:
            text = heading.get_text(" ", strip=True)
            if text:
                print("-", text[:150])

        print("\nSAFE META INFORMATION:")

        for meta in soup.find_all("meta"):
            key = meta.get("property") or meta.get("name", "")
            value = meta.get("content", "")

            if not value:
                continue

            key_lower = key.lower()

            if any(term in key_lower for term in SENSITIVE_TERMS):
                continue

            if key_lower in {
                "og:title",
                "og:type",
                "product:price:amount",
                "product:price:currency",
                "description"
            }:
                print(f"{key}: {value[:200]}")

        print("\nJSON-LD VEHICLE INFORMATION:")

        scripts = soup.find_all(
            "script",
            type="application/ld+json"
        )

        if not scripts:
            print("No JSON-LD data found.")

        for script in scripts:
            try:
                data = json.loads(script.string or script.get_text())
                inspect_jsonld(data)
            except (json.JSONDecodeError, TypeError):
                print("Could not parse one JSON-LD block.")

        print("\nTABLE ROWS (first 30):")

        for row in soup.find_all("tr")[:30]:
            cells = row.find_all(["th", "td"])
            values = [
                cell.get_text(" ", strip=True)
                for cell in cells
            ]

            if values:
                label = values[0].lower()

                if any(term in label for term in SENSITIVE_TERMS):
                    continue

                print(" | ".join(values)[:250])

    except requests.exceptions.RequestException as error:
        print("Request failed:", error)


if __name__ == "__main__":
    for source, url in SAMPLE_LISTINGS.items():
        inspect_listing(source, url)
        time.sleep(5)

    print("\nIndividual listing inspection completed.")
