"""
Campaign A/B Test Analyzer
Analyzes email/LinkedIn campaign performance: open rates, reply rates,
best subject lines, best send times, conversion by segment.

Usage:
    python scripts/analyze_campaign.py --campaigns data/campaigns.json --outreach data/*_outreach_log.csv
    python scripts/analyze_campaign.py --client "AcmeCorp" --summary
"""

import os
import csv
import json
import argparse
from datetime import datetime, timedelta
from collections import Counter, defaultdict


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")


def load_outreach_log(client: str):
    path = os.path.join(DATA_DIR, f"{client.lower().replace(' ','_')}_outreach_log.csv")
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_leads_file(client: str):
    path = os.path.join(DATA_DIR, f"{client.lower().replace(' ','_')}_leads.csv")
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_campaigns():
    path = os.path.join(DATA_DIR, "campaigns.json")
    if not os.path.exists(path):
        return {}
    with open(path, "r") as f:
        return json.load(f)


def safe_int(val: str, default=0):
    try:
        return int(val)
    except (ValueError, TypeError):
        return default


def analyze_outreach(logs: list, leads: list):
    total_sent = len([l for l in logs if l.get("action") == "sent"])
    total_replied = len([l for l in logs if l.get("action") == "replied"])
    total_meetings = len([l for l in logs if l.get("action") == "meeting_booked"])
    total_bounced = len([l for l in logs if l.get("action") == "bounced"])
    total_unsub = len([l for l in logs if l.get("action") == "unsubscribed"])

    leads_by_segment = Counter(l.get("segment", "Unknown") for l in leads)
    leads_by_status = Counter(l.get("status", "Unknown") for l in leads)

    scored_leads = [l for l in leads if safe_int(l.get("score", 0)) > 0]
    avg_score = sum(safe_int(l.get("score", 0)) for l in scored_leads) / max(len(scored_leads), 1)

    reply_rate = (total_replied / max(total_sent, 1)) * 100
    bounce_rate = (total_bounced / max(total_sent, 1)) * 100
    meeting_rate = (total_meetings / max(total_sent, 1)) * 100

    return {
        "total_sent": total_sent,
        "total_replied": total_replied,
        "total_meetings": total_meetings,
        "total_bounced": total_bounced,
        "total_unsubscribed": total_unsub,
        "reply_rate_pct": round(reply_rate, 2),
        "bounce_rate_pct": round(bounce_rate, 2),
        "meeting_rate_pct": round(meeting_rate, 2),
        "avg_lead_score": round(avg_score, 1),
        "leads_by_segment": dict(leads_by_segment),
        "leads_by_status": dict(leads_by_status),
        "total_leads": len(leads),
    }


def print_summary(stats: dict, client: str):
    print(f"\n{'='*55}")
    print(f"  CAMPAIGN ANALYSIS — {client}")
    print(f"{'='*55}")

    print(f"\n  LEAD PIPELINE")
    print(f"  {'Total leads:':<25} {stats['total_leads']}")
    print(f"  {'Avg lead score:':<25} {stats['avg_lead_score']}/100")
    print(f"  {'Leads by segment:':<25} {stats['leads_by_segment']}")

    print(f"\n  OUTREACH PERFORMANCE")
    print(f"  {'Emails sent:':<25} {stats['total_sent']}")
    print(f"  {'Replies:':<25} {stats['total_replied']}")
    print(f"  {'Meetings booked:':<25} {stats['total_meetings']}")
    print(f"  {'Bounces:':<25} {stats['total_bounced']}")
    print(f"  {'Unsubscribes:':<25} {stats['total_unsubscribed']}")

    print(f"\n  RATES")
    print(f"  {'Reply rate:':<25} {stats['reply_rate_pct']}%")
    print(f"  {'Bounce rate:':<25} {stats['bounce_rate_pct']}%")
    print(f"  {'Meeting rate:':<25} {stats['meeting_rate_pct']}%")

    print(f"\n  LEADS BY STATUS")
    for status, count in stats["leads_by_status"].items():
        print(f"  {'  ' + status + ':':<25} {count}")


def export_report(stats: dict, client: str, filepath: str = None):
    if not filepath:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(BASE_DIR, "reports", f"{client.lower().replace(' ','_')}_report_{ts}.json")

    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    report = {
        "client": client,
        "generated_at": datetime.now().isoformat(),
        "stats": stats,
        "recommendations": generate_recommendations(stats),
    }
    with open(filepath, "w") as f:
        json.dump(report, f, indent=2)
    print(f"\n  [v] Report saved: {filepath}")
    return filepath


def generate_recommendations(stats: dict):
    recs = []
    if stats["reply_rate_pct"] < 2:
        recs.append("CRITICAL: Reply rate below 2%. Rewrite subject lines and email body.")
    elif stats["reply_rate_pct"] < 5:
        recs.append("WARNING: Reply rate below 5%. A/B test new subject lines.")

    if stats["bounce_rate_pct"] > 5:
        recs.append("CRITICAL: Bounce rate above 5%. Verify emails before sending.")

    if stats["meeting_rate_pct"] < 0.5:
        recs.append("WARNING: Meeting rate low. Strengthen CTA and offer value upfront.")

    if not recs:
        recs.append("Campaign performing well. Consider scaling up volume.")

    return recs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Campaign A/B Test Analyzer")
    parser.add_argument("--client", help="Client name to analyze")
    parser.add_argument("--summary", action="store_true", help="Print summary to console")
    parser.add_argument("--export", help="Export report to file path (optional)")
    parser.add_argument("--all", action="store_true", help="Analyze all clients")
    args = parser.parse_args()

    campaigns = load_campaigns()
    if not campaigns:
        print("[!] No campaigns found.")
        exit(1)

    clients = list(campaigns.keys()) if args.all else ([args.client] if args.client else list(campaigns.keys()))

    for client in clients:
        logs = load_outreach_log(client)
        leads = load_leads_file(client)
        stats = analyze_outreach(logs, leads)

        if args.summary or args.all:
            print_summary(stats, client)

        if args.export:
            export_report(stats, client, args.export)
        elif args.summary:
            export_report(stats, client)
