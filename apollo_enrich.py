import pandas as pd
import requests
import time
from urllib.parse import urlparse

APOLLO_API_KEY = "0vgFq2tMN7jwItmJ9gchuQ"
INPUT_FILE = "/root/.claude/uploads/e5b085ba-f93e-5105-8197-af314cfac4ff/bfd572e5-Cold_Call_Log.xlsx"
OUTPUT_FILE = "/home/user/claude/enriched_contacts.xlsx"

DECISION_MAKER_TITLES = [
    "CEO", "Chief Executive Officer",
    "CFO", "Chief Financial Officer",
    "COO", "Chief Operating Officer",
    "CTO", "Chief Technology Officer",
    "CMO", "Chief Marketing Officer",
    "Founder", "Co-Founder", "Co Founder",
    "President", "Managing Director", "Owner",
    "General Manager", "Vice President", "VP",
    "Director", "Head of"
]

def extract_domain(url):
    if not url or pd.isna(url):
        return None
    url = str(url).strip()
    if not url.startswith("http"):
        url = "http://" + url
    parsed = urlparse(url)
    domain = parsed.netloc.replace("www.", "")
    return domain if domain else None

def search_people(company_name, domain):
    url = "https://api.apollo.io/v1/mixed_people/search"
    headers = {
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
        "X-Api-Key": APOLLO_API_KEY
    }
    payload = {
        "page": 1,
        "per_page": 10,
        "person_titles": DECISION_MAKER_TITLES,
        "q_organization_domains": [domain] if domain else [],
        "organization_names": [company_name] if not domain else [],
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        if resp.status_code == 200:
            return resp.json().get("people", [])
        else:
            print(f"  API error {resp.status_code}: {resp.text[:200]}")
            return []
    except Exception as e:
        print(f"  Request failed: {e}")
        return []

def main():
    df = pd.read_excel(INPUT_FILE)

    # Get unique companies (drop rows with no company name)
    companies = df[["Company", "Website"]].dropna(subset=["Company"]).drop_duplicates(subset=["Company"])
    print(f"Found {len(companies)} unique companies\n")

    results = []

    for i, row in companies.iterrows():
        company = str(row["Company"]).strip()
        domain = extract_domain(row.get("Website"))
        print(f"[{len(results)+1}/{len(companies)}] Searching: {company} ({domain or 'no domain'})")

        people = search_people(company, domain)
        print(f"  Found {len(people)} decision maker(s)")

        if not people:
            results.append({
                "Company": company,
                "Website": row.get("Website"),
                "Contact Name": "",
                "Title": "",
                "Email": "",
                "Phone": "",
                "LinkedIn": "",
            })
        else:
            for person in people:
                name = f"{person.get('first_name', '')} {person.get('last_name', '')}".strip()
                title = person.get("title", "")
                email = person.get("email", "")
                phone = ""
                # Try to get phone from sanitized_phone or phone_numbers list
                if person.get("sanitized_phone"):
                    phone = person["sanitized_phone"]
                elif person.get("phone_numbers"):
                    phone = person["phone_numbers"][0].get("sanitized_number", "")
                linkedin = person.get("linkedin_url", "")

                results.append({
                    "Company": company,
                    "Website": row.get("Website"),
                    "Contact Name": name,
                    "Title": title,
                    "Email": email,
                    "Phone": phone,
                    "LinkedIn": linkedin,
                })

        time.sleep(0.5)  # rate limit safety

    out_df = pd.DataFrame(results)
    out_df.to_excel(OUTPUT_FILE, index=False)
    print(f"\nDone! {len(results)} contacts saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
