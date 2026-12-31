
import csv
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from src.scrape import HEADERS


START_URL = "https://riyasewana.com/search/cars"

# Small diagnostic limit. Increase only after verifying
# the permitted collection limits.
MAX_PAGES = 3

OUTPUT_FILE = Path(
    "data/raw/riyasewana_pagination_test.csv"
)


def get_page(session, url):
    response = session.get(
        url,
        timeout=(10, 60)
    )
    response.raise_for_status()

    return BeautifulSoup(
        response.text,
        "html.parser"
    )


def extract_listing_urls(soup):
    urls = set()

    for link in soup.select('a[href*="/buy/"]'):
        href = link.get("href", "").strip()

        if not href:
            continue

        absolute_url = urljoin(START_URL, href)
        parsed = urlparse(absolute_url)

        if parsed.netloc != "riyasewana.com":
            continue

        if not parsed.path.startswith("/buy/"):
            continue

        clean_url = parsed._replace(
            query="",
            fragment=""
        ).geturl()

        urls.add(clean_url)

    return urls


def find_next_page(soup, current_url):
    next_link = soup.select_one(
        'a[rel="next"][href]'
    )

    if not next_link:
        return None

    return urljoin(current_url, next_link["href"])


def save_results(records):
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
            fieldnames=["source", "listing_url"]
        )

        writer.writeheader()
        writer.writerows(records)


def main():
    session = requests.Session()
    session.headers.update(HEADERS)

    current_url = START_URL
    visited_pages = set()
    discovered_urls = set()

    for page_number in range(1, MAX_PAGES + 1):

        if current_url in visited_pages:
            print("Repeated page detected. Stopping.")
            break

        print(f"\nFetching page {page_number}:")
        print(current_url)

        try:
            soup = get_page(session, current_url)
        except requests.RequestException as error:
            print("Request failed:", error)
            break

        visited_pages.add(current_url)

        page_urls = extract_listing_urls(soup)
        new_urls = page_urls - discovered_urls

        discovered_urls.update(page_urls)

        print("URLs found:", len(page_urls))
        print("New unique URLs:", len(new_urls))

        if page_number == MAX_PAGES:
            break

        next_url = find_next_page(
            soup,
            current_url
        )

        if not next_url:
            print("No next page found.")
            break

        current_url = next_url

        time.sleep(5)

    records = [
        {
            "source": "riyasewana",
            "listing_url": url
        }
        for url in sorted(discovered_urls)
    ]

    save_results(records)

    print("\n" + "=" * 50)
    print("PAGINATION TEST SUMMARY")
    print("=" * 50)

    print("Pages visited:", len(visited_pages))
    print("Unique listing URLs:", len(records))
    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
