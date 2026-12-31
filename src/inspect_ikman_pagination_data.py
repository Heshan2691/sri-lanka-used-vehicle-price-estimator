
import re
import requests
from bs4 import BeautifulSoup

from src.scrape import HEADERS

URL = "https://ikman.lk/en/ads/sri-lanka/cars"

response = requests.get(
    URL,
    headers=HEADERS,
    timeout=(10, 60)
)

response.raise_for_status()

html = response.text
soup = BeautifulSoup(html, "html.parser")

print("PAGE TITLE:")
print(soup.title.get_text(" ", strip=True))

print("\nPAGINATION ELEMENTS:")
for element in soup.select('[class*="pagination"]'):
    print(element.get_text(" ", strip=True))
    print(str(element)[:1000])

print("\nPOSSIBLE PAGINATION DATA:")

patterns = [
    r'"currentPage"\s*:\s*\d+',
    r'"totalPages"\s*:\s*\d+',
    r'"totalItems"\s*:\s*\d+',
    r'"page"\s*:\s*\d+',
    r'pageSize',
    r'nextPage',
    r'pagination',
]

for pattern in patterns:
    matches = re.findall(pattern, html, re.IGNORECASE)

    print(f"\nPattern: {pattern}")
    print("Matches:", matches[:15])

print("\nPOSSIBLE PAGE-RELATED LINKS:")

for link in soup.select("a[href]"):
    href = link.get("href", "")

    if "page=" in href.lower():
        print(
            link.get_text(" ", strip=True),
            "=>",
            href
        )

print("\nJAVASCRIPT FILES:")

for script in soup.select("script[src]"):
    print(script.get("src"))
