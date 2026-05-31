"""
LinkedIn Profile Enricher
Extracts additional profile data from LinkedIn (experience, skills, company info).
Requires LinkedIn session cookie.

Usage:
    python scripts/linkedin_enrich.py --input data/scored.csv --output data/linkedin_enriched.csv
    python scripts/linkedin_enrich.py --client "AcmeCorp" --limit 20
"""

import os
import csv
import json
import time
import argparse
import re
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.parse import quote

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
SESSION_COOKIE = os.environ.get("LINKEDIN_SESSION_COOKIE", "")


PROFILE_API = "https://www.linkedin.com/voyager/api/graphql?variables=(profileId:{profile_id})&queryId=voyagerIdentityDashProfileByMemberIdentity"


def extract_profile_id(url: str) -> str:
    if not url:
        return ""
    match = re.search(r"linkedin\.com/in/([^/?]+)", url)
    return match.group(1) if match else ""


def fetch_profile(profile_id: str):
    if not profile_id or not SESSION_COOKIE:
        return None

    url = PROFILE_API.format(profile_id=profile_id)
    headers = {
        "Cookie": f"li_at={SESSION_COOKIE}",
        "Csrf-Token": "ajax:123456",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }

    try:
        req = Request(url, headers=headers)
        resp = urlopen(req, timeout=15)
        return json.loads(resp.read().decode())
    except Exception as e:
        return None


def extract_profile_data(raw: dict) -> dict:
    profile = raw.get("data", {}).get("identityDashProfileByMemberIdentity", {})
    mini = profile.get("miniProfile", {})

    headline = mini.get("headline", "")
    public_id = mini.get("publicIdentifier", "")
    industry = mini.get("industry", {}).get("name", "") if isinstance(mini.get("industry"), dict) else ""
    location = mini.get("location", "")
    summary = profile.get("summary", "")

    positions = profile.get("positionView", [])
    current_role = ""
    company = ""
    if positions:
        pos = positions[0]
        current_role = pos.get("title", "")
        company = pos.get("companyName", "") or pos.get("company", {}).get("name", "")

    skills_data = mini.get("skills", [])
    skills = [s.get("name", "") for s in skills_data if isinstance(s, dict)]

    return {
        "headline": headline,
        "summary": (summary or "")[:500],
        "industry_linkedin": industry,
        "location_linkedin": location,
        "current_role": current_role,
        "current_company": company,
        "skills": ", ".join(skills[:10]),
        "public_id": public_id,
    }


def enrich_csv(input_file: str, output_file: str, limit: int = 0):
    if not SESSION_COOKIE:
        print("[!] Set LINKEDIN_SESSION_COOKIE environment variable")
        print("    Required for LinkedIn profile fetching")
        exit(1)

    with open(input_file, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if limit > 0:
        rows = rows[:limit]

    print(f"[*] Enriching {len(rows)} profiles from LinkedIn...")

    new_fields = ["headline", "summary", "industry_linkedin", "location_linkedin", "current_role", "current_company", "skills", "public_id"]
    enriched_count = 0

    for i, row in enumerate(rows):
        url = row.get("linkedin_url", "")
        profile_id = extract_profile_id(url)

        if not profile_id:
            print(f"  [{i+1}/{len(rows)}] No LinkedIn URL — skipped")
            for f in new_fields:
                row[f] = ""
            continue

        print(f"  [{i+1}/{len(rows)}] Fetching {profile_id}...")
        raw = fetch_profile(profile_id)

        if raw:
            data = extract_profile_data(raw)
            for f in new_fields:
                row[f] = data.get(f, "")
            enriched_count += 1
            print(f"      {data.get('current_role', 'N/A')} @ {data.get('current_company', 'N/A')}")
        else:
            print(f"      Failed to fetch")
            for f in new_fields:
                row[f] = ""

        time.sleep(1.5)

    fieldnames = list(rows[0].keys())
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n[v] Enriched {enriched_count}/{len(rows)} profiles")
    print(f"    Saved to {output_file}")


def enrich_client(client: str, limit: int = 0):
    safe_name = client.lower().replace(" ", "_").replace("'", "")
    leads_file = os.path.join(DATA_DIR, f"{safe_name}_leads.csv")
    output_file = os.path.join(DATA_DIR, f"{safe_name}_linkedin_enriched.csv")

    if not os.path.exists(leads_file):
        print(f"[!] No leads file for {client}: {leads_file}")
        return

    enrich_csv(leads_file, output_file, limit)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LinkedIn Profile Enricher")
    parser.add_argument("--input", help="Input CSV with linkedin_url column")
    parser.add_argument("--output", default="data/linkedin_enriched.csv", help="Output CSV")
    parser.add_argument("--client", help="Client name (uses their leads file)")
    parser.add_argument("--limit", type=int, default=0, help="Max profiles to enrich")
    args = parser.parse_args()

    if args.client:
        enrich_client(args.client, args.limit)
    elif args.input:
        enrich_csv(args.input, args.output, args.limit)
    else:
        print("[!] Provide --input or --client")
        parser.print_help()
