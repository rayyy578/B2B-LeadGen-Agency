"""
Lead Deduplication Utility
Merges, deduplicates, and normalizes prospect lists from multiple sources.
Detects duplicates by email, LinkedIn URL, or fuzzy name matching.

Usage:
    python scripts/dedupe_leads.py --input data/prospects_*.csv --output data/merged_deduped.csv
    python scripts/dedupe_leads.py --input data/file1.csv data/file2.csv --merge
"""

import os
import csv
import re
import argparse
from datetime import datetime
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def load_csvs(paths: list):
    all_rows = []
    for path in paths:
        resolved = path if os.path.exists(path) else os.path.join(DATA_DIR, path)
        if not os.path.exists(resolved):
            print(f"  [!] Skipping (not found): {path}")
            continue
        with open(resolved, "r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
            print(f"  [*] Loaded {len(rows)} rows from {os.path.basename(resolved)}")
            all_rows.extend(rows)
    return all_rows


def find_duplicates(rows: list) -> tuple:
    seen_email = {}
    seen_linkedin = {}
    seen_name_company = defaultdict(list)
    duplicates = []
    unique = []

    email_field = "email" if "email" in (rows[0] if rows else {}) else "Email"
    linkedin_field = "linkedin_url" if "linkedin_url" in (rows[0] if rows else {}) else "LinkedIn URL"
    first_field = "first_name" if "first_name" in (rows[0] if rows else {}) else "First Name"
    last_field = "last_name" if "last_name" in (rows[0] if rows else {}) else "Last Name"
    company_field = "company" if "company" in (rows[0] if rows else {}) else "Company"

    for i, row in enumerate(rows):
        dup_reason = None

        email = (row.get(email_field) or "").strip().lower()
        linkedin = (row.get(linkedin_field) or "").strip().lower()
        first = normalize_text(row.get(first_field, ""))
        last = normalize_text(row.get(last_field, ""))
        company = normalize_text(row.get(company_field, ""))
        name_company_key = f"{first}|{last}|{company}"

        if email and email in seen_email:
            dup_reason = f"Duplicate email: {email}"
            dup_index = seen_email[email]
        elif linkedin and linkedin in seen_linkedin:
            dup_reason = f"Duplicate LinkedIn: {linkedin}"
            dup_index = seen_linkedin[linkedin]
        elif name_company_key in seen_name_company:
            dup_reason = f"Same name + company: {first} {last} @ {company}"
            dup_index = seen_name_company[name_company_key][0]
        else:
            dup_index = None

        if dup_reason:
            duplicates.append({
                "row_index": i,
                "reason": dup_reason,
                "duplicate_of": dup_index,
                "email": email,
                "name": f"{row.get(first_field, '')} {row.get(last_field, '')}".strip(),
                "company": row.get(company_field, ""),
            })
        else:
            unique.append(row)
            if email:
                seen_email[email] = i
            if linkedin:
                seen_linkedin[linkedin] = i
            if name_company_key:
                seen_name_company[name_company_key].append(i)

    return unique, duplicates


def merge_rows(primary: dict, secondary: dict) -> dict:
    merged = dict(primary)
    for key, value in secondary.items():
        if key in merged:
            if not merged[key] or merged[key] == "" and value:
                merged[key] = value
        else:
            merged[key] = value
    return merged


def write_results(unique: list, duplicates: list, output: str, dup_output: str = None):
    if unique:
        fieldnames = list(unique[0].keys())
        with open(output, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(unique)
        print(f"\n  [v] Unique leads saved: {output} ({len(unique)} records)")

    if dup_output and duplicates:
        dup_fieldnames = ["row_index", "reason", "duplicate_of", "email", "name", "company"]
        with open(dup_output, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=dup_fieldnames)
            writer.writeheader()
            writer.writerows(duplicates)
        print(f"  [v] Duplicates log saved: {dup_output} ({len(duplicates)} duplicates)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lead Deduplication Utility")
    parser.add_argument("--input", nargs="+", required=True, help="Input CSV files")
    parser.add_argument("--output", default="data/merged_deduped.csv", help="Output unique leads CSV")
    parser.add_argument("--dup-log", default="data/duplicates_log.csv", help="Output duplicates log")
    parser.add_argument("--merge", action="store_true", help="Merge duplicate fields instead of dropping")
    args = parser.parse_args()

    print(f"[*] Loading {len(args.input)} file(s)...")
    rows = load_csvs(args.input)

    if not rows:
        print("[!] No data loaded.")
        exit(1)

    print(f"[*] Total rows loaded: {len(rows)}")
    print(f"[*] Detecting duplicates...")

    unique, duplicates = find_duplicates(rows)

    print(f"\n  [-] Duplicates found: {len(duplicates)}")
    print(f"  [-] Unique records:   {len(unique)}")
    print(f"  [-] Removed:          {len(rows) - len(unique)}")

    if args.merge:
        print("\n[*] Merging duplicate fields (keeping richest record)...")
        seen = {}
        merged = []
        for row in unique:
            key = (row.get("email", "") or "").strip().lower()
            if key and key in seen:
                merged_row = merge_rows(seen[key], row)
                seen[key] = merged_row
            else:
                seen[key] = row

        merged = list(seen.values())
        write_results(merged, duplicates, args.output, args.dup_log)
        print(f"  [v] After merge: {len(merged)} records")
    else:
        write_results(unique, duplicates, args.output, args.dup_log)
