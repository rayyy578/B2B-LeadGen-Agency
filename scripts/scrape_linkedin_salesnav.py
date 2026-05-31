"""
LinkedIn Sales Navigator Scraper
Searches Sales Navigator for prospects based on ICP filters.
Requires: LinkedIn Sales Navigator subscription + session cookie.

Usage:
    python scripts/scrape_linkedin_salesnav.py --keywords "web development agency" --geo "United States" --limit 50
"""

import os
import csv
import json
import re
import time
import argparse
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.parse import quote, urlencode


SESSION_COOKIE = os.environ.get("LINKEDIN_SESSION_COOKIE", "")
SEARCH_URL = "https://www.linkedin.com/sales-api/search?query="


def search_sales_nav(
    session_cookie: str,
    keywords: str = None,
    geo: str = None,
    title: str = None,
    industry: str = None,
    company_size: str = None,
    limit: int = 25,
    start: int = 0,
):
    filters = []

    if keywords:
        filters.append({"key": "keywords", "value": keywords})
    if geo:
        filters.append({"key": "geo", "value": geo})
    if title:
        filters.append({"key": "title", "value": title, "type": "CURRENT_TITLE"})
    if industry:
        filters.append({"key": "industry", "value": industry})
    if company_size:
        filters.append({"key": "companySize", "value": company_size})

    payload = {
        "filters": filters,
        "sort": "RELEVANCE",
        "start": start,
        "count": min(limit, 100),
    }

    headers = {
        "Content-Type": "application/json",
        "Cookie": f"li_at={session_cookie}",
        "Csrf-Token": "ajax:123456",
        "X-Restli-Protocol-Version": "2.0.0",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }

    req = Request(SEARCH_URL + quote(json.dumps(payload)), headers=headers)
    try:
        resp = urlopen(req, timeout=30)
        return json.loads(resp.read().decode())
    except Exception as e:
        print(f"  [!] API error: {e}")
        return None


def parse_results(result: dict):
    people = []
    elements = result.get("elements", [])
    for el in elements:
        item = el.get("item", {})
        person = item.get("person", {})

        people.append({
            "first_name": (person.get("firstName") or {}).get("value", ""),
            "last_name": (person.get("lastName") or {}).get("value", ""),
            "title": (item.get("headline") or ""),
            "company": ((item.get("company") or {}).get("name") or ""),
            "company_size": ((item.get("company") or {}).get("employeeCountRange") or ""),
            "industry": ((item.get("company") or {}).get("industry") or ""),
            "location": (person.get("location") or ""),
            "linkedin_url": f"https://www.linkedin.com/in/{(person.get('publicIdentifier') or {}).get('value','')}",
            "profile_id": (person.get("publicIdentifier") or {}).get("value", ""),
        })
    return people


def save_to_csv(people: list, filename: str = None):
    if not filename:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/prospects_linkedin_{ts}.csv"

    os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "first_name", "last_name", "title", "company",
            "company_size", "industry", "location", "linkedin_url", "profile_id"
        ])
        writer.writeheader()
        writer.writerows(people)

    print(f"  [v] Saved {len(people)} prospects to {filename}")
    return filename


def extract_company_size(size_range: str) -> str:
    mapping = {
        "A": "1-10",
        "B": "11-50",
        "C": "51-200",
        "D": "201-500",
        "E": "501-1000",
        "F": "1001-5000",
        "G": "5001-10000",
        "H": "10000+",
    }
    return mapping.get(size_range, size_range)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LinkedIn Sales Navigator Scraper")
    parser.add_argument("--keywords", help="Search keywords (e.g., 'web development agency')")
    parser.add_argument("--geo", default="United States", help="Geography filter")
    parser.add_argument("--title", help="Job title filter (e.g., 'CEO')")
    parser.add_argument("--industry", help="Industry filter")
    parser.add_argument("--company-size", help="Company size (e.g., 'C' for 51-200)")
    parser.add_argument("--limit", type=int, default=25, help="Total prospects to fetch")
    parser.add_argument("--output", help="Output CSV path")
    args = parser.parse_args()

    if not SESSION_COOKIE:
        print("[!] Set LINKEDIN_SESSION_COOKIE environment variable first")
        print("    $env:LINKEDIN_SESSION_COOKIE = 'your_li_at_cookie_here'")
        print("\nHow to get it:")
        print("  1. Log into linkedin.com in your browser")
        print("  2. Open DevTools > Application > Cookies > linkedin.com")
        print("  3. Copy the 'li_at' cookie value")
        exit(1)

    all_people = []
    start = 0
    per_page = min(args.limit, 100)

    print(f"[*] Searching LinkedIn Sales Navigator for {args.limit} prospects...")
    print(f"    Keywords: {args.keywords}, Geo: {args.geo}, Title: {args.title}")

    while len(all_people) < args.limit:
        print(f"  [*] Fetching results {start}-{start + per_page}...")
        result = search_sales_nav(
            session_cookie=SESSION_COOKIE,
            keywords=args.keywords,
            geo=args.geo,
            title=args.title,
            industry=args.industry,
            company_size=args.company_size,
            limit=per_page,
            start=start,
        )
        if result and result.get("elements"):
            people = parse_results(result)
            if not people:
                print("      No more results")
                break
            all_people.extend(people)
            print(f"      Found {len(people)} results (total: {len(all_people)})")
            start += per_page
            time.sleep(2)
        else:
            print("      No results or API error")
            break

    if all_people:
        save_to_csv(all_people[:args.limit], args.output)
        print(f"\n[v] Done! Total prospects collected: {min(len(all_people), args.limit)}")
    else:
        print("\n[!] No prospects found. Try different filters.")
