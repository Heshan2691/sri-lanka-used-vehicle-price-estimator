
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

SOURCES = {
    "ikman": "https://ikman.lk/en/ads/sri-lanka/cars",
    "riyasewana": "https://riyasewana.com/search/cars",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; VehiclePriceResearch/1.0)"
}


def inspect_page(source_name, url):
    print("\n" + "=" * 70)
    print(f"SOURCE: {source_name}")
    print("=" * 70)

    try:
        response = requests.get(url, headers=HEADERS, timeout=20)
        print("HTTP Status:", response.status_code)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        print("Page Title:", soup.title.get_text(strip=True) if soup.title else "N/A")
        print("HTML Length:", len(response.text))

        print("\nPotential listing links:\n")

        count = 0

        for link in soup.find_all("a", href=True):
            text = link.get_text(" ", strip=True)
            href = urljoin(url, link["href"])

            # Ignore empty or very short navigation links.
            if len(text) < 15:
                continue

            print(f"Text: {text[:120]}")
            print(f"URL:  {href}")
            print("-" * 50)

            count += 1

            if count >= 30:
                break

        print(f"\nDisplayed {count} potential links.")

    except requests.exceptions.RequestException as error:
        print("Request failed:", error)


if __name__ == "__main__":
    for source_name, url in SOURCES.items():
        inspect_page(source_name, url)
        time.sleep(5)

    print("\nInspection completed.")
