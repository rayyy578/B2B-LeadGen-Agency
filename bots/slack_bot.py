"""
Slack Bot for Real-Time Lead Notifications
Sends alerts to Slack when leads reply, meetings are booked, or bounces spike.
Uses Slack Incoming Webhooks (free).

Usage:
    python bots/slack_bot.py --webhook https://hooks.slack.com/services/XXX
    python bots/slack_bot.py --webhook https://hooks.slack.com/services/XXX --test

As a service (monitors campaigns.json for changes):
    python bots/slack_bot.py --webhook https://hooks.slack.com/services/XXX --watch
"""

import os
import json
import time
import hashlib
import argparse
from datetime import datetime
from urllib.request import Request, urlopen

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")


def send_slack(webhook_url: str, message: str, color: str = "#2563eb"):
    payload = {
        "attachments": [{
            "color": color,
            "blocks": [{
                "type": "section",
                "text": {"type": "mrkdwn", "text": message},
            }],
            "footer": "LeadGen Agency",
            "ts": int(time.time()),
        }]
    }
    req = Request(webhook_url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    try:
        resp = urlopen(req, timeout=10)
        return resp.status == 200
    except Exception as e:
        print(f"  [!] Slack error: {e}")
        return False


def notify_new_lead(webhook: str, client: str, name: str, company: str, score: str):
    msg = (
        f":new: *New Lead Added*\n"
        f"*Client:* {client}\n"
        f"*Name:* {name}\n"
        f"*Company:* {company}\n"
        f"*Score:* {score}"
    )
    return send_slack(webhook, msg, "#2563eb")


def notify_reply(webhook: str, client: str, name: str, company: str):
    msg = (
        f":envelope_with_arrow: *Reply Received!*\n"
        f"*Client:* {client}\n"
        f"*Lead:* {name} @ {company}\n"
        f"*Action required:* Qualify and forward to client"
    )
    return send_slack(webhook, msg, "#16a34a")


def notify_meeting(webhook: str, client: str, name: str, company: str):
    msg = (
        f":calendar: *Meeting Booked!*\n"
        f"*Client:* {client}\n"
        f"*Lead:* {name} @ {company}\n"
        f"*Result:* Qualified meeting scheduled"
    )
    return send_slack(webhook, msg, "#9333ea")


def notify_bounce_spike(webhook: str, client: str, bounce_rate: float):
    msg = (
        f":warning: *Bounce Rate Alert*\n"
        f"*Client:* {client}\n"
        f"*Bounce Rate:* {bounce_rate:.1f}%\n"
        f"*Action:* Verify emails and check domain reputation"
    )
    return send_slack(webhook, msg, "#dc2626")


def notify_daily_summary(webhook: str, stats: dict):
    msg = (
        f":bar_chart: *Daily Summary — {datetime.now().strftime('%b %d, %Y')}*\n"
        f"*Active Clients:* {stats.get('clients', 0)}\n"
        f"*Total Leads:* {stats.get('leads', 0)}\n"
        f"*Replies Today:* {stats.get('replies_today', 0)}\n"
        f"*Meetings Today:* {stats.get('meetings_today', 0)}\n"
        f"*Avg Reply Rate:* {stats.get('avg_reply_rate', 'N/A')}%"
    )
    return send_slack(webhook, msg, "#f59e0b")


def get_stats_from_campaigns() -> dict:
    path = os.path.join(DATA_DIR, "campaigns.json")
    if not os.path.exists(path):
        return {"clients": 0, "leads": 0, "replies_today": 0, "meetings_today": 0, "avg_reply_rate": 0}
    with open(path, "r") as f:
        campaigns = json.load(f)

    total_leads = 0
    total_replies = 0
    total_meetings = 0
    today = datetime.now().strftime("%Y-%m-%d")

    for client, data in campaigns.items():
        total_leads += data.get("leads_delivered_this_month", 0)
        total_replies += data.get("replies_received", 0)
        total_meetings += data.get("meetings_booked", 0)

        outreach_file = data.get("outreach_log", "")
        if os.path.exists(outreach_file):
            import csv
            with open(outreach_file, "r", encoding="utf-8") as lf:
                for row in csv.DictReader(lf):
                    date = row.get("date", "")
                    action = row.get("action", "")
                    if date and date.startswith(today):
                        if action == "replied": total_replies += 1
                        if action == "meeting_booked": total_meetings += 1

    avg_rate = round((total_replies / max(total_leads, 1)) * 100, 1)

    return {
        "clients": len(campaigns),
        "leads": total_leads,
        "replies_today": campaigns.get("_replies_today", 0),
        "meetings_today": campaigns.get("_meetings_today", 0),
        "avg_reply_rate": avg_rate,
    }


def watch_campaigns(webhook: str, interval: int = 60):
    print(f"[*] Watching campaigns.json every {interval}s...")
    last_hash = ""

    while True:
        path = os.path.join(DATA_DIR, "campaigns.json")
        if os.path.exists(path):
            with open(path, "r") as f:
                content = f.read()
            current_hash = hashlib.md5(content.encode()).hexdigest()

            if current_hash != last_hash and last_hash:
                print(f"  [*] Campaign data changed at {datetime.now().strftime('%H:%M:%S')}")
                stats = get_stats_from_campaigns()
                notify_daily_summary(webhook, stats)

            last_hash = current_hash

        time.sleep(interval)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Slack Bot for Lead Notifications")
    parser.add_argument("--webhook", help="Slack Incoming Webhook URL", default=os.environ.get("SLACK_WEBHOOK", ""))
    parser.add_argument("--test", action="store_true", help="Send a test message")
    parser.add_argument("--watch", action="store_true", help="Watch for campaign changes")
    parser.add_argument("--interval", type=int, default=60, help="Watch interval in seconds")
    parser.add_argument("--daily", action="store_true", help="Send daily summary")
    args = parser.parse_args()

    webhook = args.webhook or os.environ.get("SLACK_WEBHOOK", "")
    if not webhook:
        print("[!] Provide --webhook or set SLACK_WEBHOOK environment variable")
        exit(1)

    if args.test:
        print("[*] Sending test notification...")
        if send_slack(webhook, ":rocket: *LeadGen Bot Online*\nNotifications are working!", "#2563eb"):
            print("  [v] Test sent successfully!")
        else:
            print("  [!] Failed to send")

    elif args.watch:
        watch_campaigns(webhook, args.interval)

    elif args.daily:
        stats = get_stats_from_campaigns()
        notify_daily_summary(webhook, stats)
        print("[v] Daily summary sent")

    else:
        print("[*] No action specified. Use --test, --watch, or --daily")
        parser.print_help()
