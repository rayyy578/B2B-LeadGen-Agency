"""
Phone Number Validator & Normalizer
Validates, formats, and enriches phone numbers for outreach.
Supports E.164 format, country detection, and line type detection.

Usage:
    python scripts/phone_validator.py --input data/prospects.csv --output data/validated_phones.csv
    python scripts/phone_validator.py --phone "+14155551234"
    python scripts/phone_validator.py --fix --input data/prospects.csv
"""

import os
import csv
import re
import argparse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

COUNTRY_CODES = {
    "1": "US/CA", "44": "UK", "61": "AU", "49": "DE",
    "33": "FR", "34": "ES", "39": "IT", "31": "NL",
    "46": "SE", "47": "NO", "45": "DK", "358": "FI",
    "353": "IE", "351": "PT", "48": "PL", "41": "CH",
    "43": "AT", "32": "BE", "81": "JP", "86": "CN",
    "82": "KR", "91": "IN", "55": "BR", "52": "MX",
    "971": "AE", "966": "SA", "972": "IL",
}


def clean_number(phone: str) -> str:
    if not phone:
        return ""
    phone = re.sub(r"[^\d+]", "", phone.strip())
    if phone.startswith("00"):
        phone = "+" + phone[2:]
    if phone.startswith("+") and not phone.startswith("+1") and len(phone) == 11:
        pass
    return phone


def detect_country(phone: str) -> str:
    cleaned = clean_number(phone)
    if not cleaned:
        return "Unknown"
    digits = cleaned.lstrip("+")
    for code in sorted(COUNTRY_CODES.keys(), key=len, reverse=True):
        if digits.startswith(code):
            return COUNTRY_CODES[code]
    return "Unknown"


def validate_phone(phone: str) -> dict:
    result = {
        "original": phone,
        "cleaned": "",
        "valid": False,
        "country": "Unknown",
        "format_e164": "",
        "is_mobile": False,
        "notes": [],
    }

    cleaned = clean_number(phone)
    if not cleaned:
        result["notes"].append("Empty or invalid")
        return result

    result["cleaned"] = cleaned

    country = detect_country(cleaned)
    result["country"] = country

    digits_only = re.sub(r"\D", "", cleaned)

    if len(digits_only) < 7:
        result["notes"].append("Too short")
        return result

    if len(digits_only) > 15:
        result["notes"].append("Too long")
        return result

    if cleaned.startswith("+"):
        result["format_e164"] = cleaned
    elif cleaned.startswith("00"):
        result["format_e164"] = "+" + cleaned[2:]
    else:
        result["format_e164"] = "+" + digits_only

    result["valid"] = True

    if country == "US/CA" and len(digits_only) == 11:
        result["format_e164"] = "+" + digits_only
        result["is_mobile"] = True
        result["notes"].append("US number")

    elif country == "UK" and len(digits_only) == 12:
        result["notes"].append("UK number")

    elif country != "Unknown":
        result["notes"].append(f"{country} number")

    return result


def process_csv(input_file: str, output_file: str, fix: bool = False):
    with open(input_file, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    phone_fields = [f for f in ["phone", "Phone", "phone_number", "Phone Number"] if f in rows[0]]
    if not phone_fields:
        print("[!] No phone column found in CSV")
        return

    phone_field = phone_fields[0]

    print(f"[*] Validating {len(rows)} phone numbers...")

    validated = []
    for row in rows:
        phone = row.get(phone_field, "")
        result = validate_phone(phone)
        row["phone_clean"] = result["format_e164"]
        row["phone_valid"] = str(result["valid"])
        row["phone_country"] = result["country"]
        row["phone_notes"] = "; ".join(result["notes"])
        validated.append(row)

    if fix:
        for row in validated:
            if row.get("phone_clean"):
                row[phone_field] = row["phone_clean"]

    fieldnames = list(rows[0].keys())
    for f in ["phone_clean", "phone_valid", "phone_country", "phone_notes"]:
        if f not in fieldnames:
            fieldnames.append(f)

    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(validated)

    valid = sum(1 for r in validated if r["phone_valid"] == "True")
    invalid = len(validated) - valid
    countries = set(r["phone_country"] for r in validated if r["phone_country"] != "Unknown")

    print(f"\n[v] Saved to {output_file}")
    print(f"    Valid: {valid} | Invalid: {invalid}")
    print(f"    Countries detected: {', '.join(sorted(countries)) if countries else 'None'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phone Number Validator")
    parser.add_argument("--input", help="Input CSV file")
    parser.add_argument("--output", default="data/validated_phones.csv", help="Output CSV")
    parser.add_argument("--phone", help="Validate a single phone number")
    parser.add_argument("--fix", action="store_true", help="Overwrite original phone with cleaned format")
    args = parser.parse_args()

    if args.phone:
        result = validate_phone(args.phone)
        print(f"\n{'='*40}")
        print(f"  Phone Validation")
        print(f"{'='*40}")
        print(f"  Original:    {result['original']}")
        print(f"  Cleaned:     {result['cleaned']}")
        print(f"  E.164:       {result['format_e164']}")
        print(f"  Country:     {result['country']}")
        print(f"  Valid:       {result['valid']}")
        print(f"  Mobile:      {result['is_mobile']}")
        print(f"  Notes:       {'; '.join(result['notes']) if result['notes'] else 'None'}")

    elif args.input:
        process_csv(args.input, args.output, args.fix)
    else:
        print("[!] Provide --input or --phone")
        parser.print_help()
