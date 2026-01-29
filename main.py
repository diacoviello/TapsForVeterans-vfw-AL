import pandas as pd
from pathlib import Path
from scraper.vfw import scrape_vfw_nj
from scraper.legion import scrape_legion_nj
from scraper.utils import parse_legion_address
import re

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

TRACKING_FILE = OUTPUT_DIR / "Taps_For_Veterans_Outreach_Tracking.tsv"


# Optional: extract numeric post number from Post Name
def extract_post_number(post_name):
    match = re.match(r"(\d+)", post_name)
    return match.group(1) if match else ""


# Stable ID: unique key for merging / tracking
def generate_stable_id(row):
    org_abbrev = "VFW" if row["Organization"] == "VFW" else "AL"
    post_num = row.get("Post Number", "")
    city = row.get("City", "").replace(" ", "")
    return f"{org_abbrev}_{post_num}_{city}"


# Flag rows that need manual review
def needs_review(row):
    if not row.get("City") or not row.get("Zip") or len(str(row.get("Address",""))) < 5:
        return True
    return False


def clean_vfw(df):
    """
    Ensure VFW columns match AL columns:
    Organization | Post Number | Post Name | Address | City | State | Zip | County | Phone | Email | Website | Source
    """
    df = df.copy()
    # Split Post Name if needed (some VFWs have the post number inside)
    df["Post Number"] = df["Post Number"].astype(str)
    df["State"] = "NJ"
    df["Address"] = df.get("Address", "")
    df["City"] = df.get("City", "")
    df["Zip"] = df.get("Zip", "")
    df["County"] = df.get("County", "")
    df["Phone"] = df.get("Phone", "")
    df["Email"] = df.get("Email", "")
    df["Website"] = df.get("Website", "")
    df["Source"] = df.get("Source", "")
    return df[["Organization","Post Number","Post Name","Address","City","State","Zip","County","Phone","Email","Website","Source"]]


def clean_al(df):
    """
    Parse AL messy address fields into proper columns to align with VFW
    """
    df_clean = []
    for _, row in df.iterrows():
        post_name = row["Post Name"]
        raw_text = row.get("Address", "") + " " + row.get("City", "")
        street, city, state, zip_code = "", "", "NJ", ""

        # Use parse_legion_address if raw_text exists
        if raw_text.strip():
            try:
                parsed_post, street, city, state, zip_code = parse_legion_address(raw_text)
            except Exception as e:
                parsed_post, street, city, state, zip_code = post_name, "", "", "NJ", ""
        post_number = extract_post_number(post_name)
        df_clean.append({
            "Organization": "American Legion",
            "Post Number": post_number,
            "Post Name": post_name,
            "Address": street,
            "City": city,
            "State": state,
            "Zip": zip_code,
            "County": row.get("County", ""),
            "Phone": row.get("Phone",""),
            "Email": row.get("Email",""),
            "Website": row.get("Website", row.get("Source","")),
            "Source": row.get("Source","")
        })
    return pd.DataFrame(df_clean)


def main():
    print("Scraping VFW...")
    vfw = scrape_vfw_nj()
    vfw_clean = clean_vfw(vfw)

    print("Scraping American Legion...")
    al = scrape_legion_nj()
    al_clean = clean_al(al)

    print("Merging datasets...")
    df = pd.concat([vfw_clean, al_clean], ignore_index=True)

    # Stable ID & Needs Review
    df["Stable ID"] = df.apply(generate_stable_id, axis=1)
    df["Needs Review"] = df.apply(needs_review, axis=1)

    # Merge with tracking file if exists
    if TRACKING_FILE.exists():
        tracking = pd.read_csv(TRACKING_FILE, sep="\t")
        df = df.merge(tracking, on="Stable ID", how="left", suffixes=("","_old"))
    else:
        # Initialize tracking columns
        df["Initial Contact Date"] = ""
        df["Follow-up Date"] = ""
        df["Response Status"] = ""
        df["Active Partner"] = ""
        df["Preferred Contact Method"] = ""
        df["Notes"] = ""

    # Export TSV
    tsv_path = OUTPUT_DIR / "NJ_Veterans_Posts.tsv"
    df.to_csv(tsv_path, sep="\t", index=False)

    # Export Excel with frozen columns
    xlsx_path = OUTPUT_DIR / "NJ_Veterans_Posts.xlsx"
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Veterans Posts")
        ws = writer.sheets["Veterans Posts"]
        ws.freeze_panes = "D2"  # Freeze first 3 columns

    print(f"Export complete! Total posts: {len(df)}, Needs Review: {df['Needs Review'].sum()}")
    print(f"TSV: {tsv_path}")
    print(f"Excel: {xlsx_path}")


if __name__ == "__main__":
    main()
