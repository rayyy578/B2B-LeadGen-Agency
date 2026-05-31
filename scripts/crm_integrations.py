"""
CRM Integrations Module
Syncs leads and campaign data to external CRMs (HubSpot, Salesforce, Pipedrive).

Usage:
    python scripts/crm_integrations.py --client "AcmeCorp" --hubspot --api-key YOUR_KEY
    python scripts/crm_integrations.py --client "AcmeCorp" --salesforce --username U --password P --token T
    python scripts/crm_integrations.py --client "AcmeCorp" --export-csv --output data/for_hubspot.csv
"""

import os
import csv
import json
import argparse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")


def load_leads(client: str) -> list:
    safe = client.lower().replace(" ", "_").replace("'", "")
    path = os.path.join(DATA_DIR, f"{safe}_leads.csv")
    if not os.path.exists(path):
        print(f"[!] No leads file for {client}")
        return []
    with open(path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def export_csv(client: str, output: str = None, segment: str = None):
    leads = load_leads(client)
    if not leads:
        return

    if segment:
        leads = [l for l in leads if l.get("segment", "").lower() == segment.lower()]

    fieldnames = ["first_name","last_name","title","company","email","phone","linkedin_url","score","segment","status","date_added"]
    available = [f for f in fieldnames if f in leads[0]]

    if not output:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output = os.path.join(DATA_DIR, f"export_{client.lower().replace(' ','_')}_{ts}.csv")

    with open(output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=available)
        writer.writeheader()
        writer.writerows(leads)

    print(f"[v] Exported {len(leads)} leads to {output}")
    return output


def to_hubspot_format(leads: list) -> list:
    """Convert leads to HubSpot contacts API format."""
    contacts = []
    for lead in leads:
        contact = {
            "properties": [
                {"property": "firstname", "value": lead.get("first_name", "")},
                {"property": "lastname", "value": lead.get("last_name", "")},
                {"property": "jobtitle", "value": lead.get("title", "")},
                {"property": "company", "value": lead.get("company", "")},
                {"property": "email", "value": lead.get("email", "")},
                {"property": "phone", "value": lead.get("phone", "")},
                {"property": "hs_lead_status", "value": lead.get("segment", "Cold").upper()},
                {"property": "linkedin_company_page", "value": lead.get("linkedin_url", "")},
                {"property": "notes", "value": f"Import from LeadGen Agency. Score: {lead.get('score', 'N/A')}"},
            ]
        }
        contacts.append(contact)
    return contacts


def to_salesforce_format(leads: list) -> list:
    """Convert leads to Salesforce Lead object format (CSV ready)."""
    records = []
    for lead in leads:
        records.append({
            "FirstName": lead.get("first_name", ""),
            "LastName": lead.get("last_name", ""),
            "Title": lead.get("title", ""),
            "Company": lead.get("company", ""),
            "Email": lead.get("email", ""),
            "Phone": lead.get("phone", ""),
            "Website": "",
            "LeadSource": "LeadGen Agency",
            "Status": "Open - Not Contacted",
            "Rating": "Hot" if int(lead.get("score", 0)) >= 70 else "Warm" if int(lead.get("score", 0)) >= 40 else "Cold",
            "Description": f"Lead score: {lead.get('score', 'N/A')}/100 | LinkedIn: {lead.get('linkedin_url', 'N/A')}",
        })
    return records


def hubspot_import(api_key: str, client: str, segment: str = None):
    leads = load_leads(client)
    if not leads:
        return

    if segment:
        leads = [l for l in leads if l.get("segment", "").lower() == segment.lower()]

    contacts = to_hubspot_format(leads)

    from urllib.request import Request, urlopen
    url = "https://api.hubapi.com/contacts/v1/contact/batch/"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    for i in range(0, len(contacts), 100):
        batch = contacts[i:i + 100]
        payload = {"contacts": batch}
        try:
            req = Request(url, data=json.dumps(payload).encode(), headers=headers)
            resp = urlopen(req, timeout=30)
            print(f"  [v] Imported batch {i//100 + 1}: {len(batch)} contacts")
        except Exception as e:
            print(f"  [!] Batch {i//100 + 1} failed: {e}")

    print(f"\n[v] HubSpot import complete: {len(contacts)} contacts from {client}")


def salesforce_export(client: str, output: str = None, segment: str = None):
    leads = load_leads(client)
    if not leads:
        return

    if segment:
        leads = [l for l in leads if l.get("segment", "").lower() == segment.lower()]

    records = to_salesforce_format(leads)
    fieldnames = ["FirstName","LastName","Title","Company","Email","Phone","Website","LeadSource","Status","Rating","Description"]

    if not output:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output = os.path.join(DATA_DIR, f"salesforce_import_{client.lower().replace(' ','_')}_{ts}.csv")

    with open(output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    print(f"[v] Salesforce-ready CSV: {output} ({len(records)} leads)")
    print("    Import in Salesforce: Setup > Data Import > Import Leads")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CRM Integrations")
    parser.add_argument("--client", required=True, help="Client name")
    parser.add_argument("--hubspot", action="store_true", help="Import to HubSpot")
    parser.add_argument("--api-key", help="HubSpot API key")
    parser.add_argument("--salesforce", action="store_true", help="Export for Salesforce")
    parser.add_argument("--export-csv", action="store_true", help="Export to generic CSV")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--segment", choices=["Hot", "Warm", "Cold"], help="Filter by segment")
    args = parser.parse_args()

    if args.hubspot:
        if not args.api_key:
            args.api_key = os.environ.get("HUBSPOT_API_KEY", "")
        if not args.api_key:
            print("[!] Provide --api-key or set HUBSPOT_API_KEY")
            exit(1)
        hubspot_import(args.api_key, args.client, args.segment)

    elif args.salesforce:
        salesforce_export(args.client, args.output, args.segment)

    elif args.export_csv:
        export_csv(args.client, args.output, args.segment)

    else:
        print("[!] Use --hubspot, --salesforce, or --export-csv")
        parser.print_help()
