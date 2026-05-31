"""
Client Feedback Collection
Collects and manages client feedback on lead quality, campaign performance, and satisfaction.

Usage:
    python scripts/client_feedback.py --send --client "AcmeCorp" --rating 4 --comment "Good leads this week"
    python scripts/client_feedback.py --list --client "AcmeCorp"
    python scripts/client_feedback.py --average
    python scripts/client_feedback.py --export
"""

import os
import csv
import json
import argparse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
FEEDBACK_FILE = os.path.join(DATA_DIR, "feedback.json")


def _load():
    if os.path.exists(FEEDBACK_FILE):
        with open(FEEDBACK_FILE, "r") as f:
            return json.load(f)
    return {"feedback": []}


def _save(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(FEEDBACK_FILE, "w") as f:
        json.dump(data, f, indent=2)


def submit(client: str, rating: int, comment: str = "", category: str = "lead_quality"):
    if rating < 1 or rating > 5:
        print("[!] Rating must be 1-5")
        return None

    data = _load()
    entry = {
        "id": len(data["feedback"]) + 1,
        "client": client,
        "rating": rating,
        "comment": comment,
        "category": category,
        "created_at": datetime.now().isoformat(),
    }
    data["feedback"].append(entry)
    _save(data)
    return entry


def list_feedback(client: str = None, limit: int = 20):
    data = _load()
    entries = data.get("feedback", [])
    if client:
        entries = [e for e in entries if e.get("client") == client]
    return entries[-limit:]


def average_rating(client: str = None):
    data = _load()
    entries = data.get("feedback", [])
    if client:
        entries = [e for e in entries if e.get("client") == client]

    if not entries:
        return {"average": 0, "count": 0, "distribution": {}}

    ratings = [e["rating"] for e in entries]
    avg = sum(ratings) / len(ratings)
    dist = {str(i): sum(1 for r in ratings if r == i) for i in range(1, 6)}

    return {
        "average": round(avg, 2),
        "count": len(entries),
        "distribution": dist,
    }


def export_csv(output: str = None):
    data = _load()
    entries = data.get("feedback", [])
    if not entries:
        print("[!] No feedback to export")
        return

    if not output:
        ts = datetime.now().strftime("%Y%m%d")
        output = os.path.join(DATA_DIR, f"feedback_export_{ts}.csv")

    fieldnames = ["id", "client", "rating", "comment", "category", "created_at"]
    with open(output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(entries)

    print(f"[v] Exported {len(entries)} feedback entries to {output}")


def generate_survey_link(client: str) -> str:
    """Generate a feedback survey link for email or dashboard."""
    base = os.environ.get("APP_URL", "http://localhost:5000")
    return f"{base}/feedback/{client.lower().replace(' ', '_')}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Client Feedback Collection")
    parser.add_argument("--send", action="store_true", help="Submit feedback")
    parser.add_argument("--list", action="store_true", help="List feedback entries")
    parser.add_argument("--average", action="store_true", help="Show average rating")
    parser.add_argument("--export", action="store_true", help="Export to CSV")
    parser.add_argument("--client", help="Client name")
    parser.add_argument("--rating", type=int, choices=range(1, 6), help="Rating 1-5")
    parser.add_argument("--comment", default="", help="Feedback comment")
    parser.add_argument("--category", default="lead_quality", help="Feedback category")
    parser.add_argument("--output", help="Export output file")
    args = parser.parse_args()

    if args.send:
        if not args.client or not args.rating:
            print("[!] Provide --client and --rating")
            exit(1)
        entry = submit(args.client, args.rating, args.comment, args.category)
        if entry:
            print(f"[v] Feedback submitted (id={entry['id']}, rating={entry['rating']}/5)")

    elif args.list:
        entries = list_feedback(args.client)
        if entries:
            print(f"\nFeedback ({len(entries)} entries):")
            for e in entries:
                print(f"  [{e['id']:>3}] {e.get('client',''):20} {'*' * e['rating']:<5} ({e['rating']}/5) | {e.get('comment','')[:50]}")
        else:
            print("No feedback entries")

    elif args.average:
        avg = average_rating(args.client)
        if avg["count"] > 0:
            print(f"\nAverage Rating: {avg['average']}/5 ({avg['count']} ratings)")
            for r in range(1, 6):
                bar = "#" * avg["distribution"].get(str(r), 0)
                print(f"  {r}: {bar} ({avg['distribution'].get(str(r), 0)})")
        else:
            print("No ratings yet")

    elif args.export:
        export_csv(args.output)
    else:
        parser.print_help()
