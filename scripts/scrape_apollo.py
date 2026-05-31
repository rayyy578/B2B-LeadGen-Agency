"""
Apollo.io Lead Scraper
Uses Apollo's REST API to search for prospects based on ICP filters.
Free tier: 10k credits/mo.

Usage:
    python scripts/scrape_apollo.py --industry "software" --title "CEO" --limit 100
"""

import os
import csv
import json
import time
import argparse
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.parse import urlencode


API_KEY = os.environ.get("APOLLO_API_KEY", "")
BASE_URL = "https://api.apollo.io/api/v1"


def search_people(
    api_key: str,
    industry: str = None,
    title: str = None,
    company_size: str = None,
    location: str = None,
    limit: int = 25,
    page: int = 1,
):
    url = f"{BASE_URL}/mixed_people/search"
    payload = {
        "api_key": api_key,
        "page": page,
        "per_page": min(limit, 100),
        "person_titles": [title] if title else [],
        "person_locations": [location] if location else [],
        "organization_num_employees_ranges": [company_size] if company_size else [],
    }
    if industry:
        payload["organization_industry_tag_ids"] = [industry]

    req = Request(url, data=json.dumps(payload).encode(), headers={
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
    })
    try:
        resp = urlopen(req, timeout=30)
        return json.loads(resp.read().decode())
    except Exception as e:
        print(f"  [!] API error: {e}")
        return None


def parse_people(result: dict):
    people = []
    for person in result.get("people", []):
        people.append({
            "first_name": person.get("first_name", ""),
            "last_name": person.get("last_name", ""),
            "title": person.get("title", ""),
            "company": (person.get("organization") or {}).get("name", ""),
            "company_size": (person.get("organization") or {}).get("estimated_num_employees", ""),
            "industry": (person.get("organization") or {}).get("industry", ""),
            "location": person.get("city", "") + ", " + person.get("state", "") if person.get("city") else person.get("country", ""),
            "linkedin_url": person.get("linkedin_url", ""),
            "email": person.get("email", ""),
            "phone": person.get("phone", ""),
            "apollo_id": person.get("id", ""),
        })
    return people


def save_to_csv(people: list, filename: str = None):
    if not filename:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/prospects_apollo_{ts}.csv"

    os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "first_name", "last_name", "title", "company",
            "company_size", "industry", "location", "linkedin_url",
            "email", "phone", "apollo_id"
        ])
        writer.writeheader()
        writer.writerows(people)

    print(f"  [✓] Saved {len(people)} prospects to {filename}")
    return filename


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Apollo.io Lead Scraper")
    parser.add_argument("--industry", help="Industry tag (e.g., 'software')")
    parser.add_argument("--title", help="Job title filter (e.g., 'CEO')")
    parser.add_argument("--company-size", help="e.g., '1,10' for 1-10 employees")
    parser.add_argument("--location", help="Location (e.g., 'United States')")
    parser.add_argument("--limit", type=int, default=25, help="Total prospects to fetch")
    parser.add_argument("--output", help="Output CSV path")
    args = parser.parse_args()

    if not API_KEY:
        print("[!] Set APOLLO_API_KEY environment variable first")
        print("    $env:APOLLO_API_KEY = 'your_key_here'")
        exit(1)

    all_people = []
    page = 1
    per_page = min(args.limit, 100)
    pages_needed = (args.limit + per_page - 1) // per_page

    print(f"[*] Searching Apollo for {args.limit} prospects...")
    print(f"    Filters: industry={args.industry}, title={args.title}, location={args.location}")

    for p in range(1, pages_needed + 1):
        print(f"  [*] Page {p}/{pages_needed}...")
        result = search_people(
            api_key=API_KEY,
            industry=args.industry,
            title=args.title,
            company_size=args.company_size,
            location=args.location,
            limit=per_page,
            page=p,
        )
        if result and result.get("people"):
            people = parse_people(result)
            all_people.extend(people)
            print(f"      Found {len(people)} results")
            time.sleep(1)  # rate limit
        else:
            print(f"      No more results")
            break

    if all_people:
        save_to_csv(all_people, args.output)
        print(f"\n[✓] Done! Total prospects collected: {len(all_people)}")
    else:
        print("\n[!] No prospects found. Try different filters.")
