
import requests
from bs4 import BeautifulSoup

from src.scrape import HEADERS

URL = (
    "https://riyasewana.com/buy/"
    "bajaj-2-stroke-sale-matara-12895743"
)

response = requests.get(
    URL,
    headers=HEADERS,
    timeout=(10, 60)
)
response.raise_for_status()

soup = BeautifulSoup(
    response.text,
    "html.parser"
)

print("PAGE TITLE:")
print(soup.title.get_text(" ", strip=True))

print("\nH1:")
h1 = soup.select_one("h1")
print(h1.get_text(" ", strip=True) if h1 else None)

print("\nDETAIL ROWS:")
for row in soup.select(".detail-row"):
    label = row.select_one(".detail-label")
    value = row.select_one(".detail-value")

    if label and value:
        print(
            label.get_text(" ", strip=True),
            "=>",
            value.get_text(" ", strip=True)
        )

print("\nCATEGORY-RELATED TEXT:")
for element in soup.select(
    '[class*="category"], [class*="vehicle"], '
    '[class*="breadcrumb"]'
):
    text = element.get_text(" ", strip=True)

    if text:
        print(element.name, element.get("class"), "=>", text[:200])
