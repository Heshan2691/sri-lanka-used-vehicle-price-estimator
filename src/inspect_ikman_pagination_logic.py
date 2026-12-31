
import re
import requests

from src.scrape import HEADERS

JS_URL = (
    "https://ikman.lk/neo/ikman-serp-9167b7.js"
)

response = requests.get(
    JS_URL,
    headers=HEADERS,
    timeout=(10, 60)
)

response.raise_for_status()
javascript = response.text

keywords = [
    "pageNumberHref",
    "onPageClick",
    "setCurrentPage",
    "activePage",
    "pageSize",
    "currentPage",
    "paginationData",
]

print("JavaScript size:", len(javascript))

for keyword in keywords:
    matches = list(
        re.finditer(re.escape(keyword), javascript, re.IGNORECASE)
    )

    print("\n" + "=" * 70)
    print(f"KEYWORD: {keyword}")
    print("Occurrences:", len(matches))
    print("=" * 70)

    for match in matches[:5]:
        start = max(0, match.start() - 500)
        end = min(len(javascript), match.end() + 700)

        print("\n--- Context ---")
        print(javascript[start:end])
