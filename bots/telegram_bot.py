"""
Telegram Bot for Real-Time Lead Notifications
Sends alerts via Telegram when leads reply, meetings are booked, or campaigns need attention.

Setup:
    1. Message @BotFather on Telegram to create a bot and get a token
    2. Get your chat ID by messaging @userinfobot
    3. Set env vars: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

Usage:
    python bots/telegram_bot.py --test
    python bots/telegram_bot.py --watch
    python bots/telegram_bot.py --send "Hello from LeadGen!"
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

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


def send_telegram(message: str, token: str = None, chat_id: str = None):
    token = token or os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID", "")

    if not token or not chat_id:
        print("[!] Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID")
        return False

    url = TELEGRAM_API.format(token=token)
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }

    req = Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    try:
        resp = urlopen(req, timeout=10)
        return json.loads(resp.read().decode()).get("ok", False)
    except Exception as e:
        print(f"  [!] Telegram error: {e}")
        return False


def format_lead_notification(client: str, name: str, company: str, title: str, score: str) -> str:
    return (
        f"\U0001f195 *New Lead Added*\n"
        f"*Client:* {client}\n"
        f"*Name:* {name}\n"
        f"*Company:* {company}\n"
        f"*Title:* {title}\n"
        f"*Score:* {score}"
    )


def format_reply_notification(client: str, name: str, company: str) -> str:
    return (
        f"\U0001f4e8 *Reply Received!*\n"
        f"*Client:* {client}\n"
        f"*Lead:* {name} @ {company}\n"
        f"*Action:* Qualify and forward"
    )


def format_meeting_notification(client: str, name: str, company: str) -> str:
    return (
        f"\U0001f4c5 *Meeting Booked!*\n"
        f"*Client:* {client}\n"
        f"*Lead:* {name} @ {company}\n"
        f"*Result:* Qualified meeting scheduled"
    )


def format_daily_summary(campaigns: dict) -> str:
    total_leads = sum(c.get("leads_delivered_this_month", 0) for c in campaigns.values())
    total_replies = sum(c.get("replies_received", 0) for c in campaigns.values())
    total_meetings = sum(c.get("meetings_booked", 0) for c in campaigns.values())
    active = sum(1 for c in campaigns.values() if c.get("status") == "active")

    lines = [
        f"\U0001f4ca *Daily Summary*",
        f"*Date:* {datetime.now().strftime('%b %d, %Y')}",
        f"",
        f"*Active Clients:* {active}",
        f"*Total Leads:* {total_leads}",
        f"*Replies:* {total_replies}",
        f"*Meetings:* {total_meetings}",
        f"*Avg Reply Rate:* {round((total_replies / max(total_leads, 1)) * 100, 1)}%",
    ]

    for name, c in campaigns.items():
        lines.append(f"")
        lines.append(f"*{name}* ({c.get('tier', 'growth').title()})")
        lines.append(f"Leads: {c.get('leads_delivered_this_month', 0)} | Replies: {c.get('replies_received', 0)}")

    return "\n".join(lines)


def watch_campaigns(token: str = None, chat_id: str = None, interval: int = 300):
    print(f"[*] Watching campaigns every {interval}s...")
    last_hash = ""

    while True:
        path = os.path.join(DATA_DIR, "campaigns.json")
        if os.path.exists(path):
            with open(path, "r") as f:
                content = f.read()
            current_hash = hashlib.md5(content.encode()).hexdigest()

            if current_hash != last_hash and last_hash:
                campaigns = json.loads(content)
                msg = format_daily_summary(campaigns)
                send_telegram(msg, token, chat_id)

            last_hash = current_hash

        time.sleep(interval)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Telegram Bot for Lead Notifications")
    parser.add_argument("--token", help="Telegram bot token", default=os.environ.get("TELEGRAM_BOT_TOKEN", ""))
    parser.add_argument("--chat-id", help="Telegram chat ID", default=os.environ.get("TELEGRAM_CHAT_ID", ""))
    parser.add_argument("--test", action="store_true", help="Send a test message")
    parser.add_argument("--send", help="Send a custom message")
    parser.add_argument("--watch", action="store_true", help="Watch for changes")
    parser.add_argument("--interval", type=int, default=300, help="Watch interval in seconds")
    parser.add_argument("--summary", action="store_true", help="Send daily summary")
    args = parser.parse_args()

    if args.test:
        print("[*] Sending test message...")
        if send_telegram("\U0001f680 *LeadGen Bot Online*\nTelegram notifications working!", args.token, args.chat_id):
            print("  [v] Test sent!")
        else:
            print("  [!] Failed")

    elif args.send:
        if send_telegram(args.send, args.token, args.chat_id):
            print("  [v] Message sent!")
        else:
            print("  [!] Failed")

    elif args.watch:
        watch_campaigns(args.token, args.chat_id, args.interval)

    elif args.summary:
        path = os.path.join(DATA_DIR, "campaigns.json")
        if os.path.exists(path):
            with open(path, "r") as f:
                campaigns = json.load(f)
            msg = format_daily_summary(campaigns)
            send_telegram(msg, args.token, args.chat_id)
            print("  [v] Summary sent!")
        else:
            print("[!] No campaigns.json found")
    else:
        parser.print_help()
