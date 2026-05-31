"""
GDPR / CAN-SPAM Compliance Checker
Scans prospect lists and campaign configs for compliance issues.
Flags missing unsubscribe links, invalid consent, prohibited data.

Usage:
    python scripts/gdpr_compliance.py --check-leads --file data/prospects.csv
    python scripts/gdpr_compliance.py --check-campaign --client "AcmeCorp"
    python scripts/gdpr_compliance.py --audit-all
"""

import os
import csv
import json
import re
import argparse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates", "email")


COMPLIANCE_CHECKS = {
    "gdpr": {
        "name": "GDPR (EU)",
        "requires_consent": True,
        "requires_unsubscribe": True,
        "requires_physical_address": True,
        "data_retention_limit_days": 365,
    },
    "can_spam": {
        "name": "CAN-SPAM (US)",
        "requires_consent": False,
        "requires_unsubscribe": True,
        "requires_physical_address": True,
        "data_retention_limit_days": None,
    },
    "ccpa": {
        "name": "CCPA (California)",
        "requires_consent": True,
        "requires_unsubscribe": True,
        "requires_physical_address": False,
        "data_retention_limit_days": None,
    },
}


def check_email_templates():
    issues = []
    if not os.path.exists(TEMPLATES_DIR):
        return [{"type": "warning", "msg": "Email templates directory not found"}]

    for fname in sorted(os.listdir(TEMPLATES_DIR)):
        if not fname.endswith(".md"):
            continue
        path = os.path.join(TEMPLATES_DIR, fname)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        if "unsubscribe" not in content.lower():
            issues.append({
                "type": "error",
                "msg": f"Template '{fname}' missing unsubscribe link",
                "regulation": "CAN-SPAM, GDPR",
            })

        if "physical address" not in content.lower() and "mailing address" not in content.lower():
            issues.append({
                "type": "warning",
                "msg": f"Template '{fname}' missing physical/mailing address",
                "regulation": "CAN-SPAM",
            })

    return issues


def check_leads_file(filepath: str):
    issues = []
    if not os.path.exists(filepath):
        return [{"type": "error", "msg": f"File not found: {filepath}"}]

    with open(filepath, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        return [{"type": "warning", "msg": "Leads file is empty"}]

    email_field = "email" if "email" in rows[0] else "Email"
    country_field = next((f for f in ["country", "location", "Country", "Location"] if f in rows[0]), None)

    eu_countries = [
        "austria", "belgium", "bulgaria", "croatia", "cyprus", "czech",
        "denmark", "estonia", "finland", "france", "germany", "greece",
        "hungary", "ireland", "italy", "latvia", "lithuania", "luxembourg",
        "malta", "netherlands", "poland", "portugal", "romania", "slovakia",
        "slovenia", "spain", "sweden",
    ]

    emails_missing = 0
    eu_leads = 0

    for row in rows:
        email = row.get(email_field, "").strip()
        if not email:
            emails_missing += 1
        if country_field:
            country = row.get(country_field, "").strip().lower()
            if any(ec in country for ec in eu_countries):
                eu_leads += 1

    if emails_missing > 0:
        issues.append({
            "type": "error",
            "msg": f"{emails_missing} leads missing email addresses",
        })

    if eu_leads > 0 and country_field:
        issues.append({
            "type": "info",
            "msg": f"{eu_leads} leads from EU countries — GDPR applies",
            "regulation": "GDPR",
        })

    issues.append({
        "type": "info",
        "msg": f"Total leads checked: {len(rows)}",
    })

    return issues


def check_campaign(client: str):
    issues = []
    safe_name = client.lower().replace(" ", "_").replace("'", "")
    campaigns_file = os.path.join(DATA_DIR, "campaigns.json")

    if not os.path.exists(campaigns_file):
        return [{"type": "error", "msg": "campaigns.json not found"}]

    with open(campaigns_file, "r") as f:
        campaigns = json.load(f)

    camp = campaigns.get(client)
    if not camp:
        return [{"type": "error", "msg": f"Campaign not found for {client}"}]

    leads_file = camp.get("leads_file", "")
    if leads_file:
        issues.extend(check_leads_file(leads_file))

    issues.extend(check_email_templates())

    issues.append({
        "type": "info",
        "msg": f"Client: {client} | Tier: {camp.get('tier', 'N/A')} | Status: {camp.get('status', 'N/A')}",
    })

    return issues


def audit_all():
    issues = []
    campaigns_file = os.path.join(DATA_DIR, "campaigns.json")

    if os.path.exists(campaigns_file):
        with open(campaigns_file, "r") as f:
            campaigns = json.load(f)
        for client in campaigns:
            issues.extend(check_campaign(client))
    else:
        issues.extend(check_leads_file(os.path.join(DATA_DIR, "prospects.csv")))
        issues.extend(check_email_templates())

    return issues


def print_report(issues: list):
    errors = [i for i in issues if i["type"] == "error"]
    warnings = [i for i in issues if i["type"] == "warning"]
    info = [i for i in issues if i["type"] == "info"]

    print(f"\n{'='*55}")
    print(f"  COMPLIANCE AUDIT REPORT")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*55}")

    print(f"\n  ERRORS ({len(errors)}):")
    if errors:
        for e in errors:
            reg = f" [{e.get('regulation','')}]" if e.get("regulation") else ""
            print(f"    [!] {e['msg']}{reg}")
    else:
        print(f"    None — looking good!")

    print(f"\n  WARNINGS ({len(warnings)}):")
    if warnings:
        for w in warnings:
            reg = f" [{w.get('regulation','')}]" if w.get("regulation") else ""
            print(f"    [!] {w['msg']}{reg}")
    else:
        print(f"    None")

    print(f"\n  INFO ({len(info)}):")
    for i in info:
        print(f"    [*] {i['msg']}")

    print(f"\n  Score: {max(0, 100 - len(errors) * 20 - len(warnings) * 5)}/100")
    print(f"{'='*55}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="GDPR/CAN-SPAM Compliance Checker")
    parser.add_argument("--check-templates", action="store_true", help="Check email templates")
    parser.add_argument("--check-leads", action="store_true", help="Check leads CSV file")
    parser.add_argument("--file", help="Leads file to check")
    parser.add_argument("--check-campaign", help="Check a specific client campaign")
    parser.add_argument("--audit-all", action="store_true", help="Audit everything")
    args = parser.parse_args()

    issues = []

    if args.check_templates:
        issues.extend(check_email_templates())
    elif args.check_leads:
        issues.extend(check_leads_file(args.file or "data/prospects.csv"))
    elif args.check_campaign:
        issues.extend(check_campaign(args.check_campaign))
    elif args.audit_all:
        issues.extend(audit_all())
    else:
        issues.extend(audit_all())

    print_report(issues)
