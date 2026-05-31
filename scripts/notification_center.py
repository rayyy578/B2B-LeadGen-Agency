"""
Notification Center
In-app notification system for campaign events, lead updates, and system alerts.

Usage:
    python scripts/notification_center.py --send --client "AcmeCorp" --type reply --title "New Reply" --msg "John replied"
    python scripts/notification_center.py --list --client "AcmeCorp"
    python scripts/notification_center.py --mark-read --id 1
    python scripts/notification_center.py --clear --client "AcmeCorp"
"""

import os
import json
import csv
import argparse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
NOTIFICATIONS_FILE = os.path.join(DATA_DIR, "notifications.json")

NOTIFICATION_TYPES = {
    "new_lead": {"icon": "new", "color": "#2563eb"},
    "reply": {"icon": "envelope", "color": "#16a34a"},
    "meeting": {"icon": "calendar", "color": "#9333ea"},
    "bounce": {"icon": "warning", "color": "#dc2626"},
    "system": {"icon": "gear", "color": "#f59e0b"},
    "client_update": {"icon": "user", "color": "#6366f1"},
    "milestone": {"icon": "trophy", "color": "#f59e0b"},
}


def _load():
    if os.path.exists(NOTIFICATIONS_FILE):
        with open(NOTIFICATIONS_FILE, "r") as f:
            return json.load(f)
    return {"notifications": []}


def _save(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(NOTIFICATIONS_FILE, "w") as f:
        json.dump(data, f, indent=2)


def send(client: str, ntype: str, title: str, message: str = ""):
    data = _load()
    notif = {
        "id": len(data["notifications"]) + 1,
        "client": client,
        "type": ntype,
        "icon": NOTIFICATION_TYPES.get(ntype, {}).get("icon", "info"),
        "color": NOTIFICATION_TYPES.get(ntype, {}).get("color", "#64748b"),
        "title": title,
        "message": message,
        "read": False,
        "created_at": datetime.now().isoformat(),
    }
    data["notifications"].insert(0, notif)
    _save(data)
    return notif


def list_notifications(client: str = None, limit: int = 20):
    data = _load()
    notifs = data.get("notifications", [])
    if client:
        notifs = [n for n in notifs if n.get("client") == client]
    return notifs[:limit]


def mark_read(notif_id: int):
    data = _load()
    for n in data["notifications"]:
        if n["id"] == notif_id:
            n["read"] = True
            _save(data)
            return True
    return False


def mark_all_read(client: str = None):
    data = _load()
    for n in data["notifications"]:
        if client and n.get("client") != client:
            continue
        n["read"] = True
    _save(data)
    return True


def clear(client: str = None):
    data = _load()
    if client:
        data["notifications"] = [n for n in data["notifications"] if n.get("client") != client]
    else:
        data["notifications"] = []
    _save(data)


def unread_count(client: str = None):
    data = _load()
    notifs = data.get("notifications", [])
    if client:
        notifs = [n for n in notifs if n.get("client") == client]
    return sum(1 for n in notifs if not n["read"])


def auto_notify_from_campaigns():
    """Automatically create notifications from campaign data changes."""
    campaigns_file = os.path.join(DATA_DIR, "campaigns.json")
    if not os.path.exists(campaigns_file):
        return

    with open(campaigns_file, "r") as f:
        campaigns = json.load(f)

    for client, data in campaigns.items():
        replies = data.get("replies_received", 0)
        meetings = data.get("meetings_booked", 0)
        leads = data.get("leads_delivered_this_month", 0)

        if replies > 0:
            existing = list_notifications(client)
            has_reply_notif = any(
                n["type"] == "reply" and n["title"].startswith(f"{replies}")
                for n in existing
            )
            if not has_reply_notif:
                send(client, "reply", f"{replies} replies received", f"Campaign has {replies} replies this month")

        if meetings > 0 and meetings % 5 == 0:
            send(client, "milestone", f"{meetings} meetings booked!", f"Congratulations on {meetings} meetings for {client}")

        if leads >= 100 and leads % 50 == 0:
            send(client, "milestone", f"{leads} leads delivered", f"Reached {leads} leads for {client} this month")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Notification Center")
    parser.add_argument("--send", action="store_true", help="Send a notification")
    parser.add_argument("--list", action="store_true", help="List notifications")
    parser.add_argument("--mark-read", type=int, help="Mark notification as read by ID")
    parser.add_argument("--mark-all", action="store_true", help="Mark all as read")
    parser.add_argument("--clear", action="store_true", help="Clear notifications")
    parser.add_argument("--count", action="store_true", help="Show unread count")
    parser.add_argument("--auto", action="store_true", help="Auto-generate from campaigns")
    parser.add_argument("--client", help="Client name")
    parser.add_argument("--type", help="Notification type (reply, meeting, new_lead, bounce, system)")
    parser.add_argument("--title", help="Notification title")
    parser.add_argument("--msg", help="Notification message")
    args = parser.parse_args()

    if args.auto:
        auto_notify_from_campaigns()
        print("[v] Auto-notifications generated")

    elif args.send:
        if not args.client or not args.type or not args.title:
            print("[!] Provide --client, --type, and --title")
            exit(1)
        notif = send(args.client, args.type, args.title, args.msg or "")
        print(f"[v] Notification sent (id={notif['id']})")

    elif args.list:
        notifs = list_notifications(args.client)
        if notifs:
            print(f"\nNotifications ({len(notifs)}):")
            for n in notifs:
                status = "Read" if n["read"] else "UNREAD"
                print(f"  [{n['id']:>3}] [{status:<6}] [{n['type']:<12}] {n['title']} — {n.get('message','')}")
        else:
            print("No notifications")

    elif args.mark_read:
        if mark_read(args.mark_read):
            print(f"[v] Notification {args.mark_read} marked as read")
        else:
            print("[!] Notification not found")

    elif args.mark_all:
        mark_all_read(args.client)
        print("[v] All notifications marked as read")

    elif args.clear:
        clear(args.client)
        print("[v] Notifications cleared")

    elif args.count:
        count = unread_count(args.client)
        print(f"Unread: {count}")
    else:
        parser.print_help()
