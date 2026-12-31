
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.scrape import SAMPLE_LISTINGS, HEADERS

session = requests.Session()

retry_strategy = Retry(
    total=3,
    backoff_factor=2,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"]
)

session.mount("https://", HTTPAdapter(max_retries=retry_strategy))

url = SAMPLE_LISTINGS["ikman"]

try:
    response = session.get(
        url,
        headers=HEADERS,
        timeout=(10, 60)
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    print("IKMAN LOCATION DETAILS")
    print("=" * 60)

    locations = soup.select("a.subtitle-location-link--1q5zA")

    for element in locations:
        print("\nLocation:", element.get_text(" ", strip=True))
        print("URL:", element.get("href"))

        parent = element.parent
        if parent:
            print("Parent HTML:")
            print(parent.prettify()[:1000])

except requests.RequestException as error:
    print("Unable to retrieve listing:", error)
