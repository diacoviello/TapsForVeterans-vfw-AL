import re
import requests
from bs4 import BeautifulSoup
from scraper.config import EMAIL_REGEX, PHONE_REGEX, HEADERS

ZIP_REGEX = re.compile(r"\b\d{5}\b")


def extract_contacts(text):
    """Extract emails and phones from a string"""
    emails = list(set(re.findall(EMAIL_REGEX, text)))
    phones = list(set(re.findall(PHONE_REGEX, text)))
    return emails, phones


def parse_legion_address(raw_text):
    """
    Parses American Legion address blocks with weird capitalization.

    Returns:
        post_name, street, city, state, zip_code
    """

    tokens = raw_text.split()
    zip_match = ZIP_REGEX.search(raw_text)

    zip_code = zip_match.group() if zip_match else ""

    # Remove ZIP from text for easier parsing
    cleaned = raw_text.replace(zip_code, "").strip()
    words = cleaned.split()

    # Step 1: find where normal capitalization starts (street address)
    addr_start_idx = None
    for i, word in enumerate(words):
        if not word.isupper() and not word.isdigit():
            addr_start_idx = i
            break

    if addr_start_idx is None:
        return raw_text, "", "", "NJ", zip_code

    # Step 2: find city (last ALL CAPS word group)
    city_words = []
    for word in reversed(words):
        if word.isupper():
            city_words.insert(0, word)
        else:
            break

    city = " ".join(city_words).title()

    # Step 3: remaining middle is street address
    post_name = " ".join(words[:addr_start_idx])
    street_words = words[addr_start_idx: len(words) - len(city_words)]
    street = " ".join(street_words)

    return post_name, street, city, "NJ", zip_code


def crawl_page(url):
    """
    Fetches a page and extracts emails and phone numbers.
    Only catches network/parsing exceptions, not everything.
    """
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()  # Raises HTTPError for bad status codes
        soup = BeautifulSoup(r.text, "lxml")
        return extract_contacts(soup.get_text(" ", strip=True))

    except (requests.RequestException, ValueError) as e:
        print(f"[crawl_page] Failed to fetch {url}: {e}")
        return [], []
