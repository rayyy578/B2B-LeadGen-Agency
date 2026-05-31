"""
Sample Data Generator
Creates realistic sample data for testing and demonstration purposes.

Usage:
    python scripts/sample_data_generator.py --leads 100 --client "DemoClient"
    python scripts/sample_data_generator.py --outreach 50 --client "DemoClient"
    python scripts/sample_data_generator.py --all --client "DemoClient"
"""

import os
import csv
import json
import random
import argparse
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

FIRST_NAMES = ["James","Mary","John","Patricia","Robert","Jennifer","Michael","Linda",
    "David","Elizabeth","William","Barbara","Richard","Susan","Joseph","Jessica",
    "Thomas","Sarah","Christopher","Karen","Daniel","Lisa","Matthew","Nancy",
    "Anthony","Betty","Mark","Margaret","Donald","Sandra","Steven","Ashley",
    "Andrew","Kimberly","Paul","Emily","Joshua","Donna","Kenneth","Michelle"]

LAST_NAMES = ["Smith","Johnson","Williams","Brown","Jones","Garcia","Miller","Davis",
    "Rodriguez","Martinez","Hernandez","Lopez","Gonzalez","Wilson","Anderson",
    "Thomas","Taylor","Moore","Jackson","Martin","Lee","Perez","Thompson","White",
    "Harris","Sanchez","Clark","Ramirez","Lewis","Robinson","Walker","Young"]

TITLES = ["CEO","Founder","Co-Founder","VP Sales","VP Marketing","Head of Growth",
    "Director of Sales","Director of Marketing","CTO","CMO","President",
    "Head of Partnerships","VP Business Development","Chief Revenue Officer"]

COMPANIES = ["Acme Software","Beta Technologies","Gamma Solutions","Delta Systems",
    "Epsilon Cloud","Zeta Analytics","Eta Innovations","Theta Digital",
    "Iota Services","Kappa Labs","Lambda Corp","Mu Ventures",
    "Nu Systems","Xi Technologies","Omicron Solutions","Pi Industries"]

INDUSTRIES = ["Software","Information Technology","Internet","Computer Software",
    "IT Services","Marketing","Advertising","Business Services","SaaS","Cloud Computing"]

SEGMENTS = ["Hot","Warm","Cold"]
STATUSES = ["added","contacted","replied","meeting","archived"]


def generate_leads(count: int, client: str) -> list:
    leads = []
    for i in range(count):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        title = random.choice(TITLES)
        company = random.choice(COMPANIES)
        industry = random.choice(INDUSTRIES)
        score = random.randint(20, 95)
        segment = "Hot" if score >= 70 else "Warm" if score >= 40 else "Cold"
        status = random.choice(STATUSES)
        date = (datetime.now() - timedelta(days=random.randint(0, 30))).strftime("%Y-%m-%d")

        leads.append({
            "first_name": first,
            "last_name": last,
            "title": title,
            "company": company,
            "email": f"{first.lower()}.{last.lower()}@{company.lower().replace(' ','')}.com",
            "linkedin_url": f"https://linkedin.com/in/{first.lower()}{last.lower()}",
            "score": str(score),
            "segment": segment,
            "status": status,
            "date_added": date,
        })
    return leads


def generate_outreach_log(leads: list, count: int) -> list:
    logs = []
    for _ in range(min(count, len(leads) * 4)):
        lead = random.choice(leads)
        days_ago = random.randint(0, 14)
        date = (datetime.now() - timedelta(days=days_ago, hours=random.randint(0, 12))).strftime("%Y-%m-%d %H:%M:%S")
        action = random.choices(
            ["sent", "sent", "sent", "replied", "bounced", "meeting_booked", "unsubscribed"],
            weights=[40, 30, 15, 8, 4, 2, 1],
        )[0]
        logs.append({
            "date": date,
            "email": lead["email"],
            "action": action,
            "status": "done" if action != "replied" else "webhook",
            "notes": f"Auto-generated: {action}",
        })
    return logs


def generate_all(client: str, leads_count: int = 50, outreach_count: int = 100):
    safe = client.lower().replace(" ", "_").replace("'", "")

    leads = generate_leads(leads_count, client)
    leads_path = os.path.join(DATA_DIR, f"{safe}_leads.csv")
    with open(leads_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=leads[0].keys())
        w.writeheader()
        w.writerows(leads)
    print(f"[v] Generated {len(leads)} leads -> {os.path.basename(leads_path)}")

    logs = generate_outreach_log(leads, outreach_count)
    outreach_path = os.path.join(DATA_DIR, f"{safe}_outreach_log.csv")
    with open(outreach_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=logs[0].keys())
        w.writeheader()
        w.writerows(logs)
    print(f"[v] Generated {len(logs)} outreach logs -> {os.path.basename(outreach_path)}")

    campaigns_path = os.path.join(DATA_DIR, "campaigns.json")
    campaigns = {}
    if os.path.exists(campaigns_path):
        with open(campaigns_path, "r") as f:
            campaigns = json.load(f)

    replies = sum(1 for l in logs if l["action"] == "replied")
    meetings = sum(1 for l in logs if l["action"] == "meeting_booked")

    campaigns[client] = {
        "client": client,
        "tier": random.choice(["starter", "growth", "scale"]),
        "status": "active",
        "created": (datetime.now() - timedelta(days=random.randint(10, 60))).isoformat(),
        "lead_limit": 150,
        "leads_delivered_this_month": len(leads),
        "leads_in_pipeline": len([l for l in leads if l["status"] not in ("archived",)]),
        "replies_received": replies,
        "meetings_booked": meetings,
        "campaigns_run": random.randint(1, 4),
        "current_month": datetime.now().strftime("%Y-%m"),
        "leads_file": leads_path,
        "outreach_log": outreach_path,
    }

    with open(campaigns_path, "w") as f:
        json.dump(campaigns, f, indent=2)
    print(f"[v] Updated campaigns.json with {client}")

    lead_ids = [l["email"] for l in leads[:20]]
    li_path = os.path.join(DATA_DIR, f"{safe}_linkedin.csv")
    if not os.path.exists(li_path):
        with open(li_path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["first_name","last_name","linkedin_url","stage"])
            for l in leads[:20]:
                w.writerow([l["first_name"], l["last_name"], l["linkedin_url"],
                           random.choice(["pending","connection_sent","connected","dm_sent","replied"])])
        print(f"[v] Generated LinkedIn tracker -> {os.path.basename(li_path)}")

    print(f"\n[v] All sample data generated for {client}!")
    print(f"    Leads: {len(leads)} | Outreach entries: {len(logs)} | Replies: {replies} | Meetings: {meetings}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sample Data Generator")
    parser.add_argument("--leads", type=int, default=0, help="Number of leads to generate")
    parser.add_argument("--outreach", type=int, default=0, help="Number of outreach log entries")
    parser.add_argument("--client", default="SampleClient", help="Client name")
    parser.add_argument("--all", action="store_true", help="Generate all data types")
    args = parser.parse_args()

    if args.all:
        generate_all(args.client, args.leads or 50, args.outreach or 100)
    elif args.leads:
        leads = generate_leads(args.leads, args.client)
        safe = args.client.lower().replace(" ", "_").replace("'", "")
        path = os.path.join(DATA_DIR, f"{safe}_leads.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=leads[0].keys())
            w.writeheader()
            w.writerows(leads)
        print(f"[v] Generated {len(leads)} leads -> {path}")
    elif args.outreach:
        safe = args.client.lower().replace(" ", "_").replace("'", "")
        leads_path = os.path.join(DATA_DIR, f"{safe}_leads.csv")
        if not os.path.exists(leads_path):
            print(f"[!] No leads file found for {args.client}. Generate leads first.")
            exit(1)
        with open(leads_path, "r") as f:
            leads = list(csv.DictReader(f))
        logs = generate_outreach_log(leads, args.outreach)
        path = os.path.join(DATA_DIR, f"{safe}_outreach_log.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=logs[0].keys())
            w.writeheader()
            w.writerows(logs)
        print(f"[v] Generated {len(logs)} outreach logs -> {path}")
    else:
        generate_all(args.client, args.leads or 50, args.outreach or 100)
