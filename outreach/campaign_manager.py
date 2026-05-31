"""
Campaign Manager
Orchestrates the end-to-end lead generation workflow.
Manages campaign state, tracks progress per client.

Usage:
    python outreach/campaign_manager.py --init --client "ClientName"
    python outreach/campaign_manager.py --status --client "ClientName"
    python outreach/campaign_manager.py --add-leads --client "ClientName" --file data/scored.csv
"""

import os
import csv
import json
import argparse
from datetime import datetime, timedelta


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
CAMPAIGNS_FILE = os.path.join(DATA_DIR, "campaigns.json")


def load_campaigns():
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(CAMPAIGNS_FILE):
        with open(CAMPAIGNS_FILE, "r") as f:
            return json.load(f)
    return {}


def save_campaigns(campaigns):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(CAMPAIGNS_FILE, "w") as f:
        json.dump(campaigns, f, indent=2)


def init_campaign(client: str, tier: str = "growth"):
    campaigns = load_campaigns()
    if client in campaigns:
        print(f"[!] Campaign already exists for {client}")
        return

    lead_limits = {"starter": 50, "growth": 150, "scale": 300}
    campaigns[client] = {
        "client": client,
        "tier": tier,
        "status": "active",
        "created": datetime.now().isoformat(),
        "lead_limit": lead_limits.get(tier, 150),
        "leads_delivered_this_month": 0,
        "leads_in_pipeline": 0,
        "replies_received": 0,
        "meetings_booked": 0,
        "campaigns_run": 0,
        "last_updated": datetime.now().isoformat(),
        "current_month": datetime.now().strftime("%Y-%m"),
        "leads_file": os.path.join(DATA_DIR, f"{client.lower().replace(' ','_')}_leads.csv"),
        "outreach_log": os.path.join(DATA_DIR, f"{client.lower().replace(' ','_')}_outreach_log.csv"),
    }
    save_campaigns(campaigns)
    print(f"[✓] Campaign initialized for {client} ({tier} tier)")
    print(f"    Lead limit: {lead_limits.get(tier, 150)}/month")
    _init_csv(campaigns[client])


def _init_csv(campaign):
    for path, headers in [
        (campaign["leads_file"], ["first_name","last_name","title","company","email","linkedin_url","score","segment","status","date_added"]),
        (campaign["outreach_log"], ["date","email","action","status","notes"]),
    ]:
        if not os.path.exists(path):
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(headers)
            print(f"    Created: {os.path.basename(path)}")


def show_status(client: str = None):
    campaigns = load_campaigns()
    if not campaigns:
        print("[!] No campaigns found. Use --init to create one.")
        return

    if client:
        data = campaigns.get(client)
        if not data:
            print(f"[!] No campaign for {client}")
            return
        campaigns = {client: data}

    print(f"\n{'Client':<20} {'Tier':<12} {'Leads':<8} {'Replies':<8} {'Meetings':<8} {'Status'}")
    print("-" * 70)
    for name, c in campaigns.items():
        print(f"{name:<20} {c['tier']:<12} {c['leads_delivered_this_month']:<8} {c['replies_received']:<8} {c['meetings_booked']:<8} {c['status']}")


def add_leads(client: str, filepath: str):
    campaigns = load_campaigns()
    if client not in campaigns:
        print(f"[!] No campaign for {client}. Run --init first.")
        return

    if not os.path.exists(filepath):
        print(f"[!] File not found: {filepath}")
        return

    with open(filepath, "r", encoding="utf-8") as f:
        leads = list(csv.DictReader(f))

    leads_file = campaigns[client]["leads_file"]
    existing = []
    if os.path.exists(leads_file):
        with open(leads_file, "r", encoding="utf-8") as f:
            existing = list(csv.DictReader(f))

    existing_emails = {r.get("email", "") for r in existing}
    new_leads = [l for l in leads if l.get("email", "") not in existing_emails]

    added_count = 0
    with open(leads_file, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for lead in new_leads:
            writer.writerow([
                lead.get("first_name", ""),
                lead.get("last_name", ""),
                lead.get("title", ""),
                lead.get("company", ""),
                lead.get("email", ""),
                lead.get("linkedin_url", ""),
                lead.get("score", ""),
                lead.get("segment", ""),
                "added",
                datetime.now().strftime("%Y-%m-%d"),
            ])
            added_count += 1

    campaigns[client]["leads_delivered_this_month"] += added_count
    campaigns[client]["last_updated"] = datetime.now().isoformat()
    save_campaigns(campaigns)

    print(f"[✓] Added {added_count} new leads to {client}")
    print(f"    (Skipped {len(leads) - added_count} duplicates)")
    print(f"    Total leads this month: {campaigns[client]['leads_delivered_this_month']}")


def log_reply(client: str, email: str, action: str = "replied", notes: str = ""):
    campaigns = load_campaigns()
    if client not in campaigns:
        print(f"[!] No campaign for {client}")
        return

    log_file = campaigns[client]["outreach_log"]
    with open(log_file, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            email,
            action,
            "pending" if action == "replied" else "done",
            notes,
        ])

    if action == "replied":
        campaigns[client]["replies_received"] += 1
    elif action == "meeting_booked":
        campaigns[client]["meetings_booked"] += 1

    campaigns[client]["last_updated"] = datetime.now().isoformat()
    save_campaigns(campaigns)
    print(f"[✓] Logged {action} for {email}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lead Gen Campaign Manager")
    parser.add_argument("--init", action="store_true", help="Initialize new campaign")
    parser.add_argument("--client", help="Client name")
    parser.add_argument("--tier", choices=["starter", "growth", "scale"], default="growth")
    parser.add_argument("--status", action="store_true", help="Show campaign status")
    parser.add_argument("--add-leads", help="Add leads CSV to campaign")
    parser.add_argument("--log-reply", help="Log a reply by email address")
    parser.add_argument("--action", choices=["replied", "meeting_booked", "unsubscribed", "bounced"], default="replied")
    parser.add_argument("--notes", default="")
    args = parser.parse_args()

    if args.init and args.client:
        init_campaign(args.client, args.tier)
    elif args.status:
        show_status(args.client)
    elif args.add_leads and args.client:
        add_leads(args.client, args.add_leads)
    elif args.log_reply and args.client:
        log_reply(args.client, args.log_reply, args.action, args.notes)
    else:
        parser.print_help()
