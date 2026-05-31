"""
Email Verifier
Verifies email deliverability using SMTP checks and regex validation.
Helps reduce bounces before sending campaigns.

Usage:
    python scripts/verify_emails.py --input data/prospects.csv --output data/verified.csv
"""

import os
import csv
import re
import socket
import smtplib
import argparse
import asyncio
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor


EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
DISPOSABLE_DOMAINS = {
    "mailinator.com", "guerrillamail.com", "sharklasers.com",
    "tempmail.com", "10minutemail.com", "throwaway.com",
    "yopmail.com", "trashmail.com", "maildrop.cc",
}


def validate_syntax(email: str) -> bool:
    return bool(EMAIL_REGEX.match(email))


def is_disposable(email: str) -> bool:
    domain = email.split("@")[-1].lower()
    return domain in DISPOSABLE_DOMAINS


def check_mx(domain: str) -> bool:
    try:
        import dns.resolver
        answers = dns.resolver.resolve(domain, "MX")
        return len(answers) > 0
    except ImportError:
        return True
    except Exception:
        return False


def smtp_verify(email: str, timeout: int = 5) -> tuple:
    domain = email.split("@")[-1]
    try:
        mx_records = socket.gethostbyname_ex(domain)
        if not mx_records:
            return email, "no_mx", "No MX record"

        mx_host = mx_records[2][0]
        server = smtplib.SMTP(timeout=timeout)
        server.set_debuglevel(0)
        server.connect(mx_host, 25)
        server.helo(server.local_hostname)
        server.mail("check@example.com")
        code, message = server.rcpt(email)
        server.quit()

        if code == 250:
            return email, "valid", "SMTP confirmed"
        elif code == 550:
            return email, "invalid", "User not found"
        else:
            return email, "unknown", f"SMTP code {code}"

    except Exception as e:
        return email, "error", str(e)


def verify_email(email: str) -> dict:
    result = {
        "email": email,
        "syntax_valid": False,
        "disposable": False,
        "mx_exists": True,
        "smtp_status": "skipped",
        "smtp_detail": "",
        "overall": "invalid",
    }

    if not email or not validate_syntax(email):
        result["syntax_valid"] = False
        result["overall"] = "invalid_syntax"
        return result

    result["syntax_valid"] = True
    result["disposable"] = is_disposable(email)

    domain = email.split("@")[-1]
    result["mx_exists"] = check_mx(domain)

    if not result["mx_exists"]:
        result["overall"] = "no_mx"
        return result

    smtp_status, smtp_detail = smtp_verify(email)
    result["smtp_status"] = smtp_status
    result["smtp_detail"] = smtp_detail

    if smtp_status == "valid" and not result["disposable"]:
        result["overall"] = "valid"
    elif smtp_status == "valid" and result["disposable"]:
        result["overall"] = "disposable"
    else:
        result["overall"] = smtp_status

    return result


def process_csv(input_file: str, output_file: str, max_workers: int = 5):
    with open(input_file, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    print(f"[*] Verifying {len(rows)} emails...")

    emails = [(i, row.get("email", "")) for i, row in enumerate(rows)]

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = list(executor.map(lambda e: verify_email(e[1]), emails))

    verified_cols = ["syntax_valid", "disposable", "mx_exists", "smtp_status", "overall"]
    for i, result in enumerate(results):
        for col in verified_cols:
            rows[i][col] = str(result.get(col, ""))

    fieldnames = list(rows[0].keys())
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    valid = sum(1 for r in results if r["overall"] == "valid")
    invalid = sum(1 for r in results if r["overall"] in ("invalid", "invalid_syntax", "no_mx"))
    disposable_found = sum(1 for r in results if r["overall"] == "disposable")
    errors = sum(1 for r in results if r["overall"] == "error")

    print(f"\n[v] Verification complete — saved to {output_file}")
    print(f"    Valid:       {valid}")
    print(f"    Invalid:     {invalid}")
    print(f"    Disposable:  {disposable_found}")
    print(f"    Errors:      {errors}")
    print(f"    Deliverable: {valid + disposable_found}/{len(rows)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Email Verifier")
    parser.add_argument("--input", required=True, help="Input CSV with email column")
    parser.add_argument("--output", default="data/verified.csv", help="Output CSV with verification status")
    parser.add_argument("--workers", type=int, default=5, help="Parallel verification threads")
    args = parser.parse_args()

    process_csv(args.input, args.output, args.workers)
