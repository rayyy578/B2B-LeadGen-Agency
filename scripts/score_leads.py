"""
Lead Scoring Engine
Scores and segments prospects based on ICP fit signals.

Usage:
    python scripts/score_leads.py --input data/enriched.csv --output data/scored.csv
"""

import os
import csv
import argparse


WEIGHTS = {
    "decision_maker_title": 30,
    "company_size_fit": 25,
    "growth_signal": 20,
    "has_verified_email": 15,
    "has_phone": 10,
    "industry_match": 20,
    "location_match": 10,
}

DECISION_MAKER_TITLES = [
    "ceo", "founder", "co-founder", "owner", "president",
    "vp", "vice president", "head of", "director",
    "chief", "cxo", "cto", "cmo", "cfo", "coo",
]

TARGET_SIZE_RANGES = ["11-50", "51-200", "201-500"]
GOOD_INDUSTRIES = [
    "software", "information technology", "internet", "computer software",
    "it services", "marketing", "advertising", "business services",
]

GROWTH_KEYWORDS = [
    "series a", "series b", "series c", "venture", "funding",
    "growing", "hiring", "expanding",
]


def score_prospect(row: dict) -> dict:
    score = 0
    signals = []

    title = (row.get("title") or "").lower()
    company_size = (row.get("company_size") or "").strip().lower()
    industry = (row.get("industry") or "").lower()
    location = (row.get("location") or "").lower()
    email = row.get("email") or ""
    phone = row.get("phone") or ""
    funding = (row.get("company_funding") or "").lower()
    tech = (row.get("technologies_used") or "").lower()

    # Title scoring
    if any(term in title for term in DECISION_MAKER_TITLES):
        score += WEIGHTS["decision_maker_title"]
        signals.append("decision_maker")

    # Company size
    if any(r in company_size for r in TARGET_SIZE_RANGES):
        score += WEIGHTS["company_size_fit"]
        signals.append("right_size")

    # Industry
    if any(ind in industry for ind in GOOD_INDUSTRIES):
        score += WEIGHTS["industry_match"]
        signals.append("industry_match")

    # Growth signal
    if any(kw in funding for kw in GROWTH_KEYWORDS) or "growth" in tech:
        score += WEIGHTS["growth_signal"]
        signals.append("growth_signal")

    # Email verified
    if email and "@" in email:
        score += WEIGHTS["has_verified_email"]
        signals.append("has_email")

    # Phone
    if len(phone) > 6:
        score += WEIGHTS["has_phone"]
        signals.append("has_phone")

    # Location (US/UK/CA/AU)
    good_loc = any(loc in location for loc in ["united states", "united kingdom", "canada", "australia"])
    if good_loc:
        score += WEIGHTS["location_match"]
        signals.append("good_location")

    # Segment
    if score >= 70:
        segment = "Hot"
    elif score >= 40:
        segment = "Warm"
    else:
        segment = "Cold"

    return {
        "score": score,
        "signals": ";".join(signals),
        "segment": segment,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lead Scoring Engine")
    parser.add_argument("--input", required=True, help="Input CSV with prospect data")
    parser.add_argument("--output", default="data/scored.csv", help="Output CSV with scores")
    args = parser.parse_args()

    with open(args.input, "r", encoding="utf-8") as f:
        reader = list(csv.DictReader(f))

    print(f"[*] Scoring {len(reader)} prospects...")
    fieldnames = list(reader[0].keys()) + ["score", "signals", "segment"]

    for row in reader:
        result = score_prospect(row)
        row["score"] = result["score"]
        row["signals"] = result["signals"]
        row["segment"] = result["segment"]

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(reader)

    # Summary
    hot = sum(1 for r in reader if r["segment"] == "Hot")
    warm = sum(1 for r in reader if r["segment"] == "Warm")
    cold = sum(1 for r in reader if r["segment"] == "Cold")
    print(f"\n[✓] Scored {len(reader)} leads saved to {args.output}")
    print(f"    Hot:  {hot}")
    print(f"    Warm: {warm}")
    print(f"    Cold: {cold}")
