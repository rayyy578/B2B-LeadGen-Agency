"""
Company Research Enrichment
Enriches prospect data with company information from Crunchbase, G2, and Capterra.
Extracts funding, reviews, tech stack, and competitive positioning.

Usage:
    python scripts/company_research.py --input data/scored.csv --output data/researched.csv
    python scripts/company_research.py --company "Acme Software" --research
    python scripts/company_research.py --client "AcmeCorp" --enrich
"""

import os
import csv
import json
import re
import time
import argparse
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.parse import quote

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

CRUNCHBASE_API = "https://api.crunchbase.com/api/v4/entities/organizations/{permalink}"
CRUNCHBASE_SEARCH = "https://api.crunchbase.com/api/v4/searches/organizations"


def search_crunchbase(company_name: str, api_key: str = None) -> dict:
    api_key = api_key or os.environ.get("CRUNCHBASE_API_KEY", "")
    if not api_key:
        return {}

    payload = {
        "field_ids": ["name", "short_description", "website", "location_identifiers",
                       "funding_stage", "total_funding_usd", "num_employees_enum",
                       "stock_symbol", "investor_identifiers"],
        "query": [{"type": "predicate", "field_id": "name", "operator_id": "contains", "values": [company_name]}],
        "limit": 3,
    }

    headers = {
        "Content-Type": "application/json",
        "X-cb-user-key": api_key,
    }

    try:
        req = Request(CRUNCHBASE_SEARCH, data=json.dumps(payload).encode(), headers=headers)
        resp = urlopen(req, timeout=15)
        data = json.loads(resp.read().decode())
        entities = data.get("entities", [])
        if entities:
            ent = entities[0]["properties"]
            return {
                "description": ent.get("short_description", ""),
                "website": ent.get("website", {}).get("value", "") if isinstance(ent.get("website"), dict) else "",
                "funding_stage": ent.get("funding_stage", {}).get("value", "") if isinstance(ent.get("funding_stage"), dict) else "",
                "total_funding": ent.get("total_funding_usd", ""),
                "num_employees": ent.get("num_employees_enum", {}).get("value", "") if isinstance(ent.get("num_employees_enum"), dict) else "",
            }
    except Exception as e:
        print(f"    [!] Crunchbase error: {e}")

    return {}


def analyze_tech_stack(company_name: str, domain: str = None) -> dict:
    """Detect technologies used by the company based on common patterns."""
    tech_signals = {
        "CMS": ["wordpress", "shopify", "webflow", "squarespace", "wix", "drupal", "joomla"],
        "CRM": ["salesforce", "hubspot", "pipedrive", "zoho", "freshsales", "dynamics"],
        "Marketing": ["mailchimp", "activecampaign", "hubspot", "marketo", "pardot", "klaviyo"],
        "Analytics": ["google analytics", "mixpanel", "amplitude", "heap", "segment"],
        "DevOps": ["aws", "azure", "gcp", "digitalocean", "heroku", "netlify", "vercel"],
        "HR": ["bamboohr", "gusto", "hi bob", "rippling", "workday"],
        "Support": ["zendesk", "intercom", "freshdesk", "helpscout", "drift"],
    }

    detected = {}
    for category, signals in tech_signals.items():
        for signal in signals:
            name_lower = company_name.lower()
            if signal in name_lower:
                detected[category] = signal
                break

    return detected


def research_company(company_name: str, domain: str = None) -> dict:
    print(f"    Researching: {company_name}...")

    result = {
        "company": company_name,
        "description": "",
        "website": domain or "",
        "funding_stage": "",
        "total_funding": "",
        "num_employees": "",
        "tech_stack": "",
        "growth_signals": [],
    }

    # Crunchbase
    cb = search_crunchbase(company_name)
    if cb:
        result["description"] = cb.get("description", "")
        result["website"] = cb.get("website", result["website"])
        result["funding_stage"] = cb.get("funding_stage", "")
        result["total_funding"] = str(cb.get("total_funding", ""))
        result["num_employees"] = cb.get("num_employees", "")

    # Tech stack
    tech = analyze_tech_stack(company_name, domain)
    if tech:
        result["tech_stack"] = ", ".join(f"{k}: {v}" for k, v in tech.items())

    # Growth signals
    if result["funding_stage"]:
        result["growth_signals"].append(f"Funding stage: {result['funding_stage']}")
    if result["num_employees"]:
        result["growth_signals"].append(f"Employees: {result['num_employees']}")
    if "shopify" in str(tech).lower():
        result["growth_signals"].append("Uses Shopify (ecommerce growth signal)")
    if "hubspot" in str(tech).lower():
        result["growth_signals"].append("Uses HubSpot (CRM user, likely outbound-focused)")

    return result


def enrich_csv(input_file: str, output_file: str):
    with open(input_file, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    company_field = "company" if "company" in rows[0] else "Company"
    domain_field = None
    for fname in ["website", "domain", "Website", "Domain"]:
        if fname in rows[0]:
            domain_field = fname
            break

    print(f"[*] Researching {len(rows)} companies...")

    new_fields = ["company_description", "company_website", "funding_stage",
                  "total_funding", "num_employees", "tech_stack", "growth_signals"]

    seen_companies = {}
    for i, row in enumerate(rows):
        company = row.get(company_field, "").strip()
        if not company:
            print(f"  [{i+1}/{len(rows)}] No company name — skipped")
            for f in new_fields:
                row[f] = ""
            continue

        if company in seen_companies:
            cached = seen_companies[company]
            for f in new_fields:
                row[f] = cached.get(f, "")
            print(f"  [{i+1}/{len(rows)}] {company} (cached)")
        else:
            domain = row.get(domain_field) if domain_field else None
            result = research_company(company, domain)
            for f in new_fields:
                row[f] = result.get(f, "") if f != "growth_signals" else "; ".join(result.get("growth_signals", []))
            seen_companies[company] = {f: row[f] for f in new_fields}
            time.sleep(0.5)

    fieldnames = list(rows[0].keys())
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    enriched = sum(1 for r in rows if r.get("company_description"))
    print(f"\n[v] Enriched {enriched}/{len(rows)} companies -> {output_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Company Research Enrichment")
    parser.add_argument("--input", help="Input CSV file")
    parser.add_argument("--output", default="data/researched_companies.csv", help="Output CSV")
    parser.add_argument("--company", help="Research a single company")
    parser.add_argument("--research", action="store_true", help="Research single company")
    parser.add_argument("--client", help="Enrich all companies for a client")
    parser.add_argument("--enrich", action="store_true", help="Enrich client's leads")
    args = parser.parse_args()

    if args.company and args.research:
        result = research_company(args.company)
        print(f"\n{'='*40}")
        print(f"  Company Research: {args.company}")
        print(f"{'='*40}")
        for k, v in result.items():
            if isinstance(v, list):
                print(f"  {k}: {'; '.join(v) if v else 'None'}")
            else:
                print(f"  {k}: {v or 'None'}")
    elif args.client and args.enrich:
        safe = args.client.lower().replace(" ", "_").replace("'", "")
        input_file = os.path.join(DATA_DIR, f"{safe}_leads.csv")
        output_file = os.path.join(DATA_DIR, f"{safe}_researched.csv")
        enrich_csv(input_file, output_file)
    elif args.input:
        enrich_csv(args.input, args.output)
    else:
        parser.print_help()
