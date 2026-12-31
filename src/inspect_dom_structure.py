
import requests
from bs4 import BeautifulSoup

URLS = {
    "ikman": (
        "https://ikman.lk/en/ad/"
        "toyota-passo-kgc30-2010-for-sale-colombo-1"
    ),
    "riyasewana": (
        "https://riyasewana.com/buy/"
        "toyota-vitz-scp90-sale-kandy-12895805"
    ),
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; VehiclePriceResearch/1.0)"
}


def inspect_ikman(soup):
    print("\nIKMAN SPECIFICATION STRUCTURE")

    labels = soup.select("div.label--3oVZK")

    for label in labels:
        label_text = label.get_text(" ", strip=True)

        if label_text.lower() not in {
            "brand:", "model:", "year:", "condition:",
            "transmission:", "fuel:", "engine:", "mileage:"
        }:
            continue

        parent = label.parent

        print("\nLabel:", label_text)
        print("Parent text:", parent.get_text(" ", strip=True))
        print("Parent children:")

        for child in parent.find_all(recursive=False):
            print(
                "  ",
                child.name,
                child.get("class"),
                child.get_text(" ", strip=True)[:100]
            )


def inspect_riyasewana(soup):
    print("\nRIYASEWANA SPECIFICATION STRUCTURE")

    for row in soup.select("div.detail-row"):
        text = row.get_text(" ", strip=True)

        # Only inspect vehicle attributes.
        if not any(
            word in text.lower()
            for word in [
                "location", "year", "mileage", "model",
                "gear", "fuel", "engine", "condition"
            ]
        ):
            continue

        print("\nRow:", text)

        for child in row.find_all(recursive=False):
            print(
                "  ",
                child.name,
                child.get("class"),
                child.get_text(" ", strip=True)[:100]
            )


def main():
    for source, url in URLS.items():
        print("\n" + "=" * 60)
        print("SOURCE:", source)
        print("=" * 60)

        try:
            response = requests.get(
                url,
                headers=HEADERS,
                timeout=20
            )
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            if source == "ikman":
                inspect_ikman(soup)
            else:
                inspect_riyasewana(soup)

        except requests.RequestException as error:
            print("Request failed:", error)


if __name__ == "__main__":
    main()
