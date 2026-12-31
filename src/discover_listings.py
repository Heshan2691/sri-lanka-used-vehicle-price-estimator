
import csv
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from src.scrape import HEADERS


SEARCH_PAGES = {
    "ikman": "https://ikman.lk/en/ads/sri-lanka/cars",
    "riyasewana": "https://riyasewana.com/search/cars",
}

# Controlled test limit. Do not increase until collection
# conditions and extraction quality have been verified.
MAX_PAGES_PER_SOURCE = 3

REQUEST_DELAY_SECONDS = 5

OUTPUT_FILE = Path(
    "data/raw/discovered_listing_urls.csv"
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


def extract_listing_urls(soup, source):

    if source == "ikman":
        selector = 'a[href*="/en/ad/"]'
        expected_domain = "ikman.lk"
        expected_path = "/en/ad/"

    else:
        selector = 'a[href*="/buy/"]'
        expected_domain = "riyasewana.com"
        expected_path = "/buy/"

    urls = set()

    for link in soup.select(selector):

        href = link.get("href", "").strip()

        if not href:
            continue

        absolute_url = urljoin(
            SEARCH_PAGES[source],
            href
        )

        parsed = urlparse(absolute_url)

        if parsed.netloc != expected_domain:
            continue

        if not parsed.path.startswith(expected_path):
            continue

        clean_url = parsed._replace(
            query="",
            fragment=""
        ).geturl()

        urls.add(clean_url)

    return urls


def get_next_page_url(source, soup, page_number):

    if source == "ikman":

        if page_number >= MAX_PAGES_PER_SOURCE:
            return None

        return (
            f"{SEARCH_PAGES[source]}"
            f"?page={page_number + 1}"
        )

    next_link = soup.select_one(
        'a[rel="next"][href]'
    )

    if not next_link:
        return None

    return urljoin(
        SEARCH_PAGES[source],
        next_link["href"]
    )


def discover_source(session, source):

    print("\n" + "=" * 60)
    print(f"DISCOVERING: {source.upper()}")
    print("=" * 60)

    current_url = SEARCH_PAGES[source]

    visited_pages = set()
    discovered_urls = set()

    for page_number in range(
        1,
        MAX_PAGES_PER_SOURCE + 1
    ):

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

        page_urls = extract_listing_urls(
            soup,
            source
        )

        new_urls = page_urls - discovered_urls

        discovered_urls.update(page_urls)

        print("URLs found:", len(page_urls))
        print("New unique URLs:", len(new_urls))

        if page_number == MAX_PAGES_PER_SOURCE:
            break

        next_url = get_next_page_url(
            source,
            soup,
            page_number
        )

        if not next_url:
            print("No next page found.")
            break

        current_url = next_url

        time.sleep(REQUEST_DELAY_SECONDS)

    print("\nSource summary:")
    print("Pages visited:", len(visited_pages))
    print("Unique listing URLs:", len(discovered_urls))

    return discovered_urls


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
            fieldnames=[
                "source",
                "listing_url"
            ]
        )

        writer.writeheader()
        writer.writerows(records)


def main():

    session = requests.Session()
    session.headers.update(HEADERS)

    all_records = []

    for source in SEARCH_PAGES:

        urls = discover_source(
            session,
            source
        )

        for url in sorted(urls):

            all_records.append({
                "source": source,
                "listing_url": url
            })

        time.sleep(REQUEST_DELAY_SECONDS)

    save_results(all_records)

    print("\n" + "=" * 60)
    print("FINAL DISCOVERY SUMMARY")
    print("=" * 60)

    for source in SEARCH_PAGES:

        count = sum(
            1 for record in all_records
            if record["source"] == source
        )

        print(f"{source}: {count}")

    print("Total listing URLs:", len(all_records))
    print("Saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
