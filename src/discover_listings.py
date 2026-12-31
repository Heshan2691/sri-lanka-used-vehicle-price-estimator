
import csv
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from src.scrape import HEADERS


SEARCH_URL = "https://ikman.lk/en/ads/sri-lanka/cars"

# Controlled testing limit.
# Keep this low until collection conditions are verified.
MAX_PAGES = 10

REQUEST_DELAY_SECONDS = 5

OUTPUT_FILE = Path("data/raw/discovered_listing_urls_batch_02.csv")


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

    for link in soup.select('a[href*="/en/ad/"]'):

        href = link.get("href", "").strip()

        if not href:
            continue

        absolute_url = urljoin(
            SEARCH_URL,
            href
        )

        parsed = urlparse(absolute_url)

        if parsed.netloc not in {
            "ikman.lk",
            "www.ikman.lk"
        }:
            continue

        if not parsed.path.startswith("/en/ad/"):
            continue

        clean_url = parsed._replace(
            query="",
            fragment=""
        ).geturl()

        urls.add(clean_url)

    return urls


def get_next_page_url(page_number):

    if page_number >= MAX_PAGES:
        return None

    return f"{SEARCH_URL}?page={page_number + 1}"


def discover_listings(session):

    print("\n" + "=" * 60)
    print("DISCOVERING IKMAN CAR LISTINGS")
    print("=" * 60)

    current_url = SEARCH_URL

    visited_pages = set()
    discovered_urls = set()

    for page_number in range(1, MAX_PAGES + 1):

        if current_url in visited_pages:
            print("Repeated page detected. Stopping.")
            break

        print(f"\nPage {page_number}:")
        print(current_url)

        try:
            soup = get_page(
                session,
                current_url
            )

        except requests.RequestException as error:
            print("Request failed:", error)
            break

        visited_pages.add(current_url)

        page_urls = extract_listing_urls(soup)

        new_urls = page_urls - discovered_urls

        discovered_urls.update(page_urls)

        print("URLs found:", len(page_urls))
        print("New unique URLs:", len(new_urls))

        next_url = get_next_page_url(page_number)

        if not next_url:
            break

        current_url = next_url

        time.sleep(REQUEST_DELAY_SECONDS)

    print("\nDiscovery summary:")
    print("Pages visited:", len(visited_pages))
    print("Unique listing URLs:", len(discovered_urls))

    return discovered_urls


def save_results(urls):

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
            fieldnames=[
                "source",
                "listing_url"
            ]
        )

        writer.writeheader()

        for url in sorted(urls):

            writer.writerow({
                "source": "ikman",
                "listing_url": url
            })


def main():

    session = requests.Session()

    session.headers.update(HEADERS)

    urls = discover_listings(session)

    save_results(urls)

    print("\n" + "=" * 60)
    print("FINAL DISCOVERY SUMMARY")
    print("=" * 60)

    print("Source: ikman")
    print("Total unique listing URLs:", len(urls))
    print("Saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
