
import re
import requests

from urllib.parse import urljoin
from src.scrape import HEADERS

BASE_URL = "https://ikman.lk"
JS_PATH = "/neo/ikman-serp-9167b7.js"
JS_URL = urljoin(BASE_URL, JS_PATH)

KEYWORDS = [
    "pageSize",
    "pagination",
    "currentPage",
    "totalPages",
    "offset",
    "limit",
    "nextPage",
    "api/",
    "graphql",
]

def main():
    print("Downloading JavaScript file:")
    print(JS_URL)

    response = requests.get(
        JS_URL,
        headers=HEADERS,
        timeout=(10, 60)
    )
    response.raise_for_status()

    javascript = response.text

    print("\nHTTP Status:", response.status_code)
    print("JavaScript size:", len(javascript), "characters")

    for keyword in KEYWORDS:
        print("\n" + "=" * 60)
        print("KEYWORD:", keyword)
        print("=" * 60)

        matches = list(
            re.finditer(
                re.escape(keyword),
                javascript,
                re.IGNORECASE
            )
        )

        print("Occurrences:", len(matches))

        for match in matches[:5]:
            start = max(0, match.start() - 250)
            end = min(len(javascript), match.end() + 350)

            print("\n--- Matching snippet ---")
            print(javascript[start:end])

    print("\nInspection completed.")


if __name__ == "__main__":
    main()
