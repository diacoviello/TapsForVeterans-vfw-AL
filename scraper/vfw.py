import requests
import pandas as pd
from bs4 import BeautifulSoup
from scraper.config import HEADERS

def scrape_vfw_nj():
    url = "https://vfwnj.org/di/vfw/v2/postroster.asp"
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "lxml")
    rows = soup.select("table tr")

    records = []
    for row in rows[1:]:
        cols = [c.get_text(strip=True) for c in row.find_all("td")]
        if len(cols) < 5:
            continue

        records.append({
            "Organization": "VFW",
            "Post Name": cols[0],
            "Post Number": cols[1],
            "City": cols[2],
            "County": cols[3],
            "Phone": cols[4],
            "Email": "",
            "Website": "",
            "Source": url
        })

    return pd.DataFrame(records)
