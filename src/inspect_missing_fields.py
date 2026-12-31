
import requests
from bs4 import BeautifulSoup

from src.scrape import SAMPLE_LISTINGS, HEADERS


def inspect_ikman(soup):
    print("\n--- IKMAN ---")

    print("PAGE TITLE:")
    print(soup.title.get_text(strip=True) if soup.title else None)

    print("\nH1:")
    h1 = soup.select_one("h1")
    print(h1.get_text(" ", strip=True) if h1 else None)

    print("\nALL VEHICLE DETAILS:")
    for label in soup.select("div.label--3oVZK"):
        value = label.find_next_sibling()
        if value:
            print(
                label.get_text(" ", strip=True),
                "=>",
                value.get_text(" ", strip=True)
            )


def inspect_riyasewana(soup):
    print("\n--- RIYASEWANA ---")

    print("PAGE TITLE:")
    print(soup.title.get_text(strip=True) if soup.title else None)

    print("\nH1:")
    h1 = soup.select_one("h1")
    print(h1.get_text(" ", strip=True) if h1 else None)

    print("\nALL VEHICLE DETAILS:")
    for row in soup.select(".detail-row"):
        label = row.select_one(".detail-label")
        value = row.select_one(".detail-value")

        if label and value:
            print(
                label.get_text(" ", strip=True),
                "=>",
                value.get_text(" ", strip=True)
            )


def main():
    for source, url in SAMPLE_LISTINGS.items():
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=20
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        if source == "ikman":
            inspect_ikman(soup)
        elif source == "riyasewana":
            inspect_riyasewana(soup)


if __name__ == "__main__":
    main()
