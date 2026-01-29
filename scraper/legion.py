import re
import requests
import pandas as pd
from bs4 import BeautifulSoup
from scraper.config import HEADERS
from scraper.utils import parse_legion_address


def extract_post_number(post_name):
    match = re.match(r"(\d+)", post_name)
    return match.group(1) if match else ""


def scrape_legion_nj():
    url = "https://www.njamericanlegion.org/nj-posts-by-county"

    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.raise_for_status()
    except requests.RequestException as e:
        print(f"[scrape_legion_nj] Failed to fetch {url}: {e}")
        return pd.DataFrame()

    soup = BeautifulSoup(r.text, "lxml")
    records = []

    county_blocks = soup.select("div.tab-text-container")
    for block in county_blocks:
        county_div = block.select_one("div.tab-description")
        if not county_div:
            continue
        county = county_div.get_text(strip=True)

        entries = block.select("p.rteBlock")
        for entry in entries:
            raw_text = entry.get_text(" ", strip=True)
            post_name, street, city, state, zip_code = parse_legion_address(raw_text)

            phone = ""
            next_link = entry.find_next_sibling("a")
            if next_link and next_link.get("href", "").startswith("tel:"):
                phone = next_link.get_text(strip=True)

            post_number = extract_post_number(post_name)
            records.append({
                "Organization": "American Legion",
                "Post Name": post_name,
                "Post Number": post_number,
                "Address": street,
                "City": city,
                "State": state,
                "Zip": zip_code,
                "County": county,
                "Phone": phone,
                "Email": "",
                "Website": url,
                "Source": url
            })

    return pd.DataFrame(records)
