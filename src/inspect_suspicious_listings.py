import hashlib
import requests
from bs4 import BeautifulSoup

from src.scrape import HEADERS

URLS = [
    "https://ikman.lk/en/ad/toyota-prius-2016-for-sale-colombo-437",
    "https://ikman.lk/en/ad/toyota-axio-g-grade-2019-for-sale-colombo-8",
]

session = requests.Session()
session.headers.update(HEADERS)

for url in URLS:
    print("\n" + "=" * 70)
    print("REQUESTED URL:", url)

    try:
        response = session.get(url, timeout=(10, 60))
        print("HTTP STATUS:", response.status_code)
        print("FINAL URL:", response.url)

        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        title = soup.find("h1")
        title_text = title.get_text(" ", strip=True) if title else None

        price = soup.select_one(".price-section--3xCm3")
        price_text = price.get_text(" ", strip=True) if price else None

        print("LISTING TITLE:", title_text)
        print("PRICE:", price_text)

        print(
            "HTML SHA256:",
            hashlib.sha256(response.text.encode("utf-8")).hexdigest()
        )

        print("\nVEHICLE DETAILS:")

        for label in soup.select(".label--3oVZK"):
            value_element = label.find_next_sibling(
                class_="value--1lKHt"
            )

            if value_element:
                print(
                    label.get_text(" ", strip=True),
                    "=>",
                    value_element.get_text(" ", strip=True)
                )

    except requests.RequestException as error:
        print("REQUEST FAILED:", error)