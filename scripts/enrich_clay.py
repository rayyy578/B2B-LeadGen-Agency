"""
Clay Enrichment Script
Enriches prospect data using Clay's API.
Free tier: 100 credits/mo.

Usage:
    python scripts/enrich_clay.py --input data/prospects.csv --output data/enriched.csv
"""

import os
import csv
import json
import time
import argparse
from urllib.request import Request, urlopen


API_KEY = os.environ.get("CLAY_API_KEY", "")
BASE_URL = "https://api.clay.com/v3"


def enrich_person(api_key: str, email: str = None, linkedin_url: str = None):
    url = f"{BASE_URL}/enrich/person"
    payload = {}
    if email:
        payload["email"] = email
    elif linkedin_url:
        payload["linkedin_url"] = linkedin_url
    else:
        return None

    req = Request(url, data=json.dumps(payload).encode(), headers={
        "Content-Type": "application/json",
        "X-API-Key": api_key,
    })
    try:
        resp = urlopen(req, timeout=30)
        return json.loads(resp.read().decode())
    except Exception as e:
        print(f"    [!] Enrich error: {e}")
        return None


def read_csv(filepath: str):
    with open(filepath, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(filepath: str, rows: list, fieldnames: list):
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clay Prospect Enrichment")
    parser.add_argument("--input", required=True, help="Input CSV with prospects")
    parser.add_argument("--output", default="data/enriched.csv", help="Output enriched CSV")
    args = parser.parse_args()

    if not API_KEY:
        print("[!] Set CLAY_API_KEY environment variable first")
        print("    $env:CLAY_API_KEY = 'your_key_here'")
        exit(1)

    prospects = read_csv(args.input)
    print(f"[*] Enriching {len(prospects)} prospects with Clay...")

    enriched = []
    new_fields = [
        "phone", "company_size", "company_revenue", "company_funding",
        "technologies_used", "social_url", "verified_email"
    ]

    for i, p in enumerate(prospects):
        print(f"  [{i+1}/{len(prospects)}] {p.get('first_name','')} {p.get('last_name','')}")
        result = enrich_person(
            API_KEY,
            email=p.get("email"),
            linkedin_url=p.get("linkedin_url"),
        )
        if result:
            org = result.get("organization") or {}
            p["phone"] = result.get("phone", "")
            p["company_size"] = org.get("estimated_num_employees", "")
            p["company_revenue"] = org.get("estimated_revenue", "")
            p["company_funding"] = org.get("total_funding", "")
            p["technologies_used"] = ", ".join([t.get("name","") for t in (org.get("technologies") or [])])
            p["social_url"] = result.get("linkedin_url", "")
            p["verified_email"] = result.get("verified_email", "")
        else:
            for f in new_fields:
                p.setdefault(f, "")

        enriched.append(p)
        time.sleep(0.5)

    fieldnames = list(prospects[0].keys()) + [f for f in new_fields if f not in prospects[0]]
    write_csv(args.output, enriched, fieldnames)
    print(f"\n[✓] Enriched {len(enriched)} prospects saved to {args.output}")
