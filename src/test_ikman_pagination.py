
import time
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from src.scrape import HEADERS

BASE_URL = "https://ikman.lk/en/ads/sri-lanka/cars"

TEST_PAGES = [
    BASE_URL,
    f"{BASE_URL}?page=2",
    f"{BASE_URL}?page=3",
]


def extract_listing_urls(soup):
    urls = set()

    for link in soup.select('a[href*="/en/ad/"]'):
        href = link.get("href", "").strip()

        if not href:
            continue

        absolute_url = urljoin(BASE_URL, href)
        parsed = urlparse(absolute_url)

        if parsed.netloc != "ikman.lk":
            continue

        if not parsed.path.startswith("/en/ad/"):
            continue

        clean_url = parsed._replace(
            query="",
            fragment=""
        ).geturl()

        urls.add(clean_url)

    return urls


def main():
    session = requests.Session()
    session.headers.update(HEADERS)

    all_page_urls = {}

    for index, page_url in enumerate(TEST_PAGES):

        print("\n" + "=" * 60)
        print(f"TESTING PAGE {index + 1}")
        print("=" * 60)
        print("URL:", page_url)

        try:
            response = session.get(
                page_url,
                timeout=(10, 60)
            )

            response.raise_for_status()

            soup = BeautifulSoup(
                response.text,
                "html.parser"
            )

            urls = extract_listing_urls(soup)

            all_page_urls[index + 1] = urls

            print("HTTP Status:", response.status_code)
            print("Page title:", soup.title.get_text(
                " ", strip=True
            ))
            print("HTML size:", len(response.text))
            print("Listing URLs found:", len(urls))

            print("\nFirst 5 listing URLs:")

            for url in sorted(urls)[:5]:
                print(url)

            if index < len(TEST_PAGES) - 1:
                time.sleep(5)

        except requests.RequestException as error:
            print("Request failed:", error)

    print("\n" + "=" * 60)
    print("PAGINATION COMPARISON")
    print("=" * 60)

    for page_number, urls in all_page_urls.items():
        print(f"Page {page_number}: {len(urls)} URLs")

    for first_page in all_page_urls:
        for second_page in all_page_urls:
            if first_page >= second_page:
                continue

            overlap = (
                all_page_urls[first_page]
                & all_page_urls[second_page]
            )

            print(
                f"Overlap between page {first_page} "
                f"and page {second_page}: {len(overlap)}"
            )


if __name__ == "__main__":
    main()
