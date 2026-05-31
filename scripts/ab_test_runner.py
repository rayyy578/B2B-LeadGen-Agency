"""
A/B Split Test Runner
Splits leads into test groups, serves different email variants,
and tracks performance to determine the winning variant.

Usage:
    python scripts/ab_test_runner.py --client "AcmeCorp" --init
    python scripts/ab_test_runner.py --client "AcmeCorp" --status
    python scripts/ab_test_runner.py --client "AcmeCorp" --winner
"""

import os
import csv
import json
import random
import argparse
from datetime import datetime, timedelta
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")


AB_TEST_FIELDS = [
    "test_id", "client", "variant", "start_date", "end_date",
    "leads_count", "emails_sent", "opens", "replies", "meetings_booked",
    "bounces", "unsubscribes", "status", "subject_line", "body_variant",
]


def get_ab_path(client: str = None):
    if client:
        safe = client.lower().replace(" ", "_").replace("'", "")
        return os.path.join(DATA_DIR, f"{safe}_ab_tests.csv")
    return os.path.join(DATA_DIR, "ab_tests.csv")


def init_test(client: str, variants: int = 2, days: int = 14):
    path = get_ab_path(client)
    exists = os.path.exists(path)

    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(AB_TEST_FIELDS)

        test_id = f"{client.lower().replace(' ','_')}_ab_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        start = datetime.now().strftime("%Y-%m-%d")
        end = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
        subject_lines = [
            "Quick idea for {company}",
            "{first_name}, let\u2019s try something new",
            "{first_name} \u2014 a better way",
            "Short question about {company}",
        ]

        for v in range(1, variants + 1):
            writer.writerow([
                test_id, client, f"V{v}", start, end,
                0, 0, 0, 0, 0, 0, 0, "running",
                subject_lines[v % len(subject_lines)],
                f"variant_{v}",
            ])

    print(f"[v] A/B test initialized: {test_id}")
    print(f"    Variants: {variants}")
    print(f"    Duration: {days} days ({start} \u2192 {end})")
    print(f"    Tracked in: {os.path.basename(path)}")
    return test_id


def show_status(client: str):
    path = get_ab_path(client)
    if not os.path.exists(path):
        print(f"[!] No A/B tests found for {client}")
        return

    with open(path, "r", encoding="utf-8") as f:
        tests = list(csv.DictReader(f))

    client_tests = [t for t in tests if t["client"] == client]
    if not client_tests:
        print(f"[!] No A/B tests for {client}")
        return

    test_groups = defaultdict(list)
    for t in client_tests:
        test_groups[t["test_id"]].append(t)

    print(f"\n{'='*55}")
    print(f"  A/B TESTS \u2014 {client}")
    print(f"{'='*55}")

    for test_id, variants in sorted(test_groups.items()):
        status = variants[0]["status"]
        start = variants[0]["start_date"]
        end = variants[0]["end_date"]
        total_sent = sum(int(v.get("emails_sent", 0)) for v in variants)
        total_replies = sum(int(v.get("replies", 0)) for v in variants)

        print(f"\n  Test: {test_id}")
        print(f"  Status: {status} | {start} \u2192 {end} | Total sent: {total_sent}")
        print(f"  {'Variant':<12} {'Sent':<8} {'Opens':<8} {'Replies':<8} {'Meetings':<8} {'Reply Rate':<12}")
        print(f"  {'-'*56}")
        for v in variants:
            sent = int(v.get("emails_sent", 0))
            opens = int(v.get("opens", 0))
            replies = int(v.get("replies", 0))
            meetings = int(v.get("meetings_booked", 0))
            rate = f"{(replies/max(sent,1))*100:.1f}%"
            subject = v.get("subject_line", "")[:40]
            print(f"  {v['variant']:<12} {sent:<8} {opens:<8} {replies:<8} {meetings:<8} {rate:<12}")
            print(f"  {'':12} Subject: {subject}")
        print()


def find_winner(client: str):
    path = get_ab_path(client)
    if not os.path.exists(path):
        print(f"[!] No A/B tests found for {client}")
        return

    with open(path, "r", encoding="utf-8") as f:
        tests = list(csv.DictReader(f))

    client_tests = [t for t in tests if t["client"] == client]
    test_groups = defaultdict(list)
    for t in client_tests:
        test_groups[t["test_id"]].append(t)

    for test_id, variants in test_groups.items():
        best_variant = None
        best_rate = -1

        print(f"\n  Test: {test_id}")
        print(f"  {'Variant':<12} {'Reply Rate':<12} {'Meeting Rate':<12} {'Score'}")
        print(f"  {'-'*48}")

        for v in variants:
            sent = int(v.get("emails_sent", 0))
            replies = int(v.get("replies", 0))
            meetings = int(v.get("meetings_booked", 0))
            reply_rate = replies / max(sent, 1)
            meeting_rate = meetings / max(sent, 1)
            score = (reply_rate * 0.6 + meeting_rate * 0.4) * 100

            print(f"  {v['variant']:<12} {reply_rate*100:.1f}%{'':8} {meeting_rate*100:.1f}%{'':8} {score:.1f}")

            if score > best_rate:
                best_rate = score
                best_variant = v

        if best_variant:
            print(f"\n  >>> WINNER: {best_variant['variant']} (score: {best_rate:.1f})")
            print(f"      Subject: {best_variant['subject_line']}")
            print(f"      Reply rate: {(int(best_variant.get('replies',0))/max(int(best_variant.get('emails_sent',0)),1))*100:.1f}%")
        print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="A/B Split Test Runner")
    parser.add_argument("--client", required=True, help="Client name")
    parser.add_argument("--init", action="store_true", help="Initialize a new A/B test")
    parser.add_argument("--variants", type=int, default=2, help="Number of variants (default: 2)")
    parser.add_argument("--days", type=int, default=14, help="Test duration in days (default: 14)")
    parser.add_argument("--status", action="store_true", help="Show test status")
    parser.add_argument("--winner", action="store_true", help="Declare winner")
    args = parser.parse_args()

    if args.init:
        init_test(args.client, args.variants, args.days)
    elif args.status:
        show_status(args.client)
    elif args.winner:
        find_winner(args.client)
    else:
        print("[!] Use --init, --status, or --winner")
        parser.print_help()
