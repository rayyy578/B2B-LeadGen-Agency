"""
LinkedIn Outreach Automation
Manages LinkedIn connection requests, follow-ups, and DM sequences.
Generates CSV logs that track outreach status per profile.

Usage:
    python scripts/linkedin_automation.py --init --client "AcmeCorp"
    python scripts/linkedin_automation.py --add-prospects --client "AcmeCorp" --file data/scored.csv
    python scripts/linkedin_automation.py --queue --client "AcmeCorp" --dry-run
"""

import os
import csv
import json
import argparse
from datetime import datetime, timedelta


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")


STAGES = ["pending", "connection_sent", "connected", "dm_sent", "replied", "meeting_booked", "no_response", "skipped"]


def get_li_path(client: str):
    return os.path.join(DATA_DIR, f"{client.lower().replace(' ','_')}_linkedin.csv")


def init_tracker(client: str):
    path = get_li_path(client)
    if os.path.exists(path):
        print(f"[!] LinkedIn tracker already exists for {client}")
        return

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "first_name", "last_name", "title", "company",
            "linkedin_url", "profile_id", "score", "segment",
            "stage", "connection_sent_date", "connected_date",
            "dm_sent_date", "replied_date", "notes",
        ])
    print(f"[v] LinkedIn tracker created: {os.path.basename(path)}")


def add_prospects(client: str, filepath: str):
    if not os.path.exists(filepath):
        print(f"[!] File not found: {filepath}")
        return

    with open(filepath, "r", encoding="utf-8") as f:
        prospects = list(csv.DictReader(f))

    li_path = get_li_path(client)
    existing = []
    if os.path.exists(li_path):
        with open(li_path, "r", encoding="utf-8") as f:
            existing = list(csv.DictReader(f))

    existing_urls = {r.get("linkedin_url", "").strip().lower() for r in existing}
    new_count = 0

    with open(li_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for p in prospects:
            url = (p.get("linkedin_url", "") or "").strip().lower()
            if url and url in existing_urls:
                continue
            writer.writerow([
                p.get("first_name", ""),
                p.get("last_name", ""),
                p.get("title", ""),
                p.get("company", ""),
                p.get("linkedin_url", ""),
                p.get("profile_id", p.get("apollo_id", "")),
                p.get("score", ""),
                p.get("segment", ""),
                "pending",
                "", "", "", "", "",
            ])
            if url:
                existing_urls.add(url)
            new_count += 1

    print(f"[v] Added {new_count} new prospects to LinkedIn tracker for {client}")


def queue_outreach(client: str, dry_run: bool = False):
    li_path = get_li_path(client)
    if not os.path.exists(li_path):
        print(f"[!] No LinkedIn tracker for {client}")
        return

    with open(li_path, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    today = datetime.now()
    pending = []
    for i, row in enumerate(rows):
        stage = row.get("stage", "pending").strip()

        if stage == "pending":
            pending.append(row)
        elif stage == "connection_sent":
            sent_date = row.get("connection_sent_date", "")
            if sent_date:
                try:
                    sent = datetime.strptime(sent_date.strip(), "%Y-%m-%d")
                    if (today - sent).days >= 5 and row.get("connected_date", "").strip() == "":
                        pending.append(row)
                except ValueError:
                    pass
        elif stage == "connected":
            connected_date = row.get("connected_date", "")
            if connected_date:
                try:
                    connected = datetime.strptime(connected_date.strip(), "%Y-%m-%d")
                    if (today - connected).days >= 3 and row.get("dm_sent_date", "").strip() == "":
                        pending.append(row)
                except ValueError:
                    pass

    print(f"\n{'='*50}")
    print(f"  LinkedIn Outreach Queue — {client}")
    print(f"{'='*50}")
    print(f"\n  Total in tracker: {len(rows)}")
    print(f"  Ready for action: {len(pending)}")
    print(f"\n  {'Stage':<25} {'Count':<8}")
    print(f"  {'-'*33}")
    stage_counts = {s: 0 for s in STAGES}
    for row in rows:
        stage = row.get("stage", "pending").strip()
        if stage in stage_counts:
            stage_counts[stage] += 1
    for stage, count in stage_counts.items():
        if count > 0:
            print(f"  {stage:<25} {count:<8}")

    if dry_run:
        print(f"\n  [DRY RUN] No changes made.")
        print(f"  To execute, run without --dry-run.")
        return

    if pending:
        print(f"\n  Next actions to perform manually:")
        print(f"  {'#'*50}")
        for p in pending[:10]:
            stage = p.get("stage", "pending").strip()
            name = f"{p.get('first_name','')} {p.get('last_name','')}".strip()
            company = p.get("company", "")
            url = p.get("linkedin_url", "")
            action = "Send connection request" if stage == "pending" else "Follow up on connection" if stage == "connection_sent" else "Send DM"
            print(f"    [{action}] {name} @ {company}")
            print(f"             {url}")
        if len(pending) > 10:
            print(f"    ... and {len(pending) - 10} more")
        print(f"  {'#'*50}")
    else:
        print(f"\n  Nothing to do. All prospects are up to date.")


def show_stats(client: str):
    li_path = get_li_path(client)
    if not os.path.exists(li_path):
        print(f"[!] No LinkedIn tracker for {client}")
        return

    with open(li_path, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    stage_counts = Counter(r.get("stage", "pending").strip() for r in rows)
    segment_counts = Counter(r.get("segment", "Unknown").strip() for r in rows)

    print(f"\n{'='*40}")
    print(f"  LinkedIn Outreach — {client}")
    print(f"{'='*40}")
    print(f"\n  Total prospects: {len(rows)}")
    print(f"\n  By Stage:")
    for stage, count in sorted(stage_counts.items()):
        print(f"    {stage:<20} {count}")
    print(f"\n  By Segment:")
    for seg, count in sorted(segment_counts.items()):
        print(f"    {seg:<20} {count}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LinkedIn Outreach Automation")
    parser.add_argument("--init", action="store_true", help="Initialize LinkedIn tracker for client")
    parser.add_argument("--add-prospects", help="Add prospects CSV to LinkedIn tracker")
    parser.add_argument("--queue", action="store_true", help="Show outreach queue (who to contact next)")
    parser.add_argument("--stats", action="store_true", help="Show LinkedIn outreach stats")
    parser.add_argument("--client", required=True, help="Client name")
    parser.add_argument("--file", help="CSV file with prospects")
    parser.add_argument("--dry-run", action="store_true", help="Preview without making changes")
    args = parser.parse_args()

    if args.init:
        init_tracker(args.client)
    if args.add_prospects:
        add_prospects(args.client, args.add_prospects)
    if args.queue:
        queue_outreach(args.client, args.dry_run)
    if args.stats:
        show_stats(args.client)
    if not any([args.init, args.add_prospects, args.queue, args.stats]):
        parser.print_help()
