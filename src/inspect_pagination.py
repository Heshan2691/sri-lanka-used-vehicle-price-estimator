
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

from src.discover_listings import SEARCH_PAGES
from src.scrape import HEADERS


def inspect_page(source, url):
    print("\n" + "=" * 65)
    print("SOURCE:", source)
    print("=" * 65)

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=(10, 60)
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    print("\nPAGINATION LINKS")
    print("-" * 40)

    found = set()

    for link in soup.select("a[href]"):
        text = link.get_text(" ", strip=True)
        href = link.get("href", "")

        if any(word in text.lower() for word in [
            "next", "older", "more", "1", "2", "3"
        ]) or any(word in href.lower() for word in [
            "page=", "offset=", "start="
        ]):
            absolute_url = urljoin(url, href)

            if absolute_url not in found:
                found.add(absolute_url)
                print("Text:", text[:60])
                print("URL:", absolute_url)
                print()

    print("\nPAGINATION-RELATED HTML")
    print("-" * 40)

    for element in soup.select(
        '[class*="pagination"], [class*="pager"]'
    ):
        print(element.prettify()[:3000])

    # Inspect the Riyasewana Bajaj listing card, if present.
    if source == "riyasewana":
        print("\nBAJAJ LISTING CARD")
        print("-" * 40)

        for link in soup.select('a[href*="bajaj-2-stroke"]'):
            parent = link

            for _ in range(3):
                if parent.parent:
                    parent = parent.parent

            print(parent.prettify()[:3000])


def main():
    for source, url in SEARCH_PAGES.items():
        try:
            inspect_page(source, url)
        except requests.RequestException as error:
            print(f"Request failed for {source}: {error}")


if __name__ == "__main__":
    main()
