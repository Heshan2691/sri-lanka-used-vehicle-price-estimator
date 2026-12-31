
import re
import time
import requests
from bs4 import BeautifulSoup

SAMPLE_LISTINGS = {
    "ikman": (
        "https://ikman.lk/en/ad/"
        "toyota-passo-kgc30-2010-for-sale-colombo-1"
    ),
    "riyasewana": (
        "https://riyasewana.com/buy/"
        "toyota-vitz-scp90-sale-kandy-12895805"
    ),
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; VehiclePriceResearch/1.0)"
}

FIELD_KEYWORDS = re.compile(
    r"\b(price|year|mileage|kilomet|fuel|transmission|"
    r"engine|condition|location|registered|brand|model|"
    r"negotiable|automatic|manual|petrol|diesel|hybrid)\b",
    re.IGNORECASE
)

SENSITIVE_KEYWORDS = re.compile(
    r"phone|telephone|mobile|contact|email|seller|owner",
    re.IGNORECASE
)

PHONE_PATTERN = re.compile(r"\+?\d[\d\s().-]{7,}\d")


def safe_text(value):
    """Remove contact details and avoid printing long phone-like numbers."""

    value = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL]", value)
    value = PHONE_PATTERN.sub("[NUMBER REDACTED]", value)
    return value.strip()


def inspect_listing(source, url):
    print("\n" + "=" * 70)
    print("SOURCE:", source)
    print("=" * 70)

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=20
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        print("Page title:",
              soup.title.get_text(" ", strip=True) if soup.title else "N/A")

        print("\nPOTENTIAL VEHICLE INFORMATION ELEMENTS:\n")

        displayed = 0
        seen = set()

        for element in soup.find_all(True):
            # Avoid scripts, styles, and other non-visible content.
            if element.name in {"script", "style", "noscript"}:
                continue

            text = element.get_text(" ", strip=True)

            if not text or len(text) > 250:
                continue

            if not FIELD_KEYWORDS.search(text):
                continue

            if SENSITIVE_KEYWORDS.search(text):
                continue

            text = safe_text(text)

            if len(text) < 3 or text in seen:
                continue

            seen.add(text)

            classes = element.get("class", [])
            element_id = element.get("id", "")

            print("Tag:", element.name)
            print("Class:", " ".join(classes)[:150])
            print("ID:", str(element_id)[:100])
            print("Text:", text[:200])
            print("-" * 50)

            displayed += 1

            if displayed >= 40:
                break

        if displayed == 0:
            print("No matching elements found.")

    except requests.exceptions.RequestException as error:
        print("Request failed:", error)


if __name__ == "__main__":
    for source, url in SAMPLE_LISTINGS.items():
        inspect_listing(source, url)
        time.sleep(5)

    print("\nField inspection completed.")
