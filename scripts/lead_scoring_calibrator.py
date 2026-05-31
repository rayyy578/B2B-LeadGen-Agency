"""
Lead Scoring Calibrator
Interactive tool to adjust scoring weights and see real-time impact on segment distribution.

Usage:
    python scripts/lead_scoring_calibrator.py --input data/prospects.csv
    python scripts/lead_scoring_calibrator.py --input data/prospects.csv --weights '{"decision_maker_title":40,"company_size_fit":20}'
    python scripts/lead_scoring_calibrator.py --client "AcmeCorp" --optimize
"""

import os
import sys
import csv
import json
import argparse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

DEFAULT_WEIGHTS = {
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
GOOD_INDUSTRIES = ["software", "information technology", "internet", "computer software", "saas"]
GROWTH_KEYWORDS = ["series a", "series b", "venture", "funding", "growth"]


def score_prospect(row: dict, weights: dict) -> dict:
    score = 0
    signals = []

    title = (row.get("title") or "").lower()
    company_size = (row.get("company_size") or "").strip().lower()
    industry = (row.get("industry") or "").lower()
    location = (row.get("location") or "").lower()
    email = row.get("email") or ""
    phone = row.get("phone") or ""
    funding = (row.get("company_funding") or "").lower()

    if any(term in title for term in DECISION_MAKER_TITLES):
        score += weights.get("decision_maker_title", 30)
        signals.append("decision_maker")
    if any(r in company_size for r in TARGET_SIZE_RANGES):
        score += weights.get("company_size_fit", 25)
        signals.append("right_size")
    if any(ind in industry for ind in GOOD_INDUSTRIES):
        score += weights.get("industry_match", 20)
        signals.append("industry_match")
    if any(kw in funding for kw in GROWTH_KEYWORDS):
        score += weights.get("growth_signal", 20)
        signals.append("growth_signal")
    if email and "@" in email:
        score += weights.get("has_verified_email", 15)
        signals.append("has_email")
    if len(phone) > 6:
        score += weights.get("has_phone", 10)
        signals.append("has_phone")
    if any(loc in location for loc in ["united states", "united kingdom", "canada", "australia"]):
        score += weights.get("location_match", 10)
        signals.append("good_location")

    if score >= 70:
        segment = "Hot"
    elif score >= 40:
        segment = "Warm"
    else:
        segment = "Cold"

    return {"score": score, "segment": segment, "signals": ";".join(signals)}


def calibrate(input_file: str, weights: dict = None, output: str = None):
    if weights is None:
        weights = DEFAULT_WEIGHTS.copy()

    with open(input_file, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("[!] No data found")
        return

    results = []
    for row in rows:
        result = score_prospect(row, weights)
        results.append(result)

    total = len(results)
    hot = sum(1 for r in results if r["segment"] == "Hot")
    warm = sum(1 for r in results if r["segment"] == "Warm")
    cold = total - hot - warm

    print(f"\n{'='*50}")
    print(f"  SCORING CALIBRATION")
    print(f"{'='*50}")
    print(f"\n  Weights:")
    for k, v in sorted(weights.items()):
        print(f"    {k}: {v}")
    print(f"\n  Results ({total} prospects):")
    print(f"    Hot:  {hot} ({hot/total*100:.1f}%)")
    print(f"    Warm: {warm} ({warm/total*100:.1f}%)")
    print(f"    Cold: {cold} ({cold/total*100:.1f}%)")
    print(f"    Avg Score: {sum(r['score'] for r in results)/total:.1f}")

    if output:
        fieldnames = list(rows[0].keys()) + ["calibrated_score", "calibrated_segment", "calibrated_signals"]
        with open(output, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for i, row in enumerate(rows):
                row["calibrated_score"] = results[i]["score"]
                row["calibrated_segment"] = results[i]["segment"]
                row["calibrated_signals"] = results[i]["signals"]
                writer.writerow(row)
        print(f"\n  [v] Saved to {output}")

    return {"hot": hot, "warm": warm, "cold": cold, "total": total, "weights": weights}


def optimize(input_file: str):
    """Try different weight combinations to find a good distribution (20-30% Hot, 40-50% Warm)."""
    adjustments = [
        {"decision_maker_title": 35, "company_size_fit": 20, "has_verified_email": 10},
        {"decision_maker_title": 25, "company_size_fit": 30, "industry_match": 25, "location_match": 15},
        {"decision_maker_title": 40, "growth_signal": 25, "has_verified_email": 20, "has_phone": 15},
        {"decision_maker_title": 30, "company_size_fit": 25, "growth_signal": 15, "industry_match": 20, "location_match": 10},
    ]

    print(f"\n{'='*55}")
    print(f"  OPTIMIZING SCORING WEIGHTS")
    print(f"{'='*55}")

    best = None
    best_diff = float("inf")

    for i, adj in enumerate(adjustments):
        weights = DEFAULT_WEIGHTS.copy()
        weights.update(adj)
        result = calibrate(input_file, weights)

        if result["total"] > 0:
            hot_pct = result["hot"] / result["total"]
            warm_pct = result["warm"] / result["total"]
            ideal_hot = 0.25
            ideal_warm = 0.45
            diff = abs(hot_pct - ideal_hot) + abs(warm_pct - ideal_warm) * 0.5

            print(f"  [{i+1}] Score: {diff:.3f}")

            if diff < best_diff:
                best_diff = diff
                best = (weights, result)

    if best:
        weights, result = best
        print(f"\n  >>> BEST CONFIGURATION:")
        for k, v in sorted(weights.items()):
            print(f"      {k}: {v}")
        print(f"      Distribution: Hot {result['hot']} | Warm {result['warm']} | Cold {result['cold']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lead Scoring Calibrator")
    parser.add_argument("--input", help="Input CSV file")
    parser.add_argument("--client", help="Client name (uses their leads file)")
    parser.add_argument("--weights", help="JSON string of custom weights")
    parser.add_argument("--output", help="Output CSV with calibrated scores")
    parser.add_argument("--optimize", action="store_true", help="Try multiple weight configs")
    parser.add_argument("--save", help="Save optimal weights to file")
    args = parser.parse_args()

    if args.client:
        safe = args.client.lower().replace(" ", "_").replace("'", "")
        input_file = os.path.join(DATA_DIR, f"{safe}_leads.csv")
    else:
        input_file = args.input

    if not input_file or not os.path.exists(input_file):
        print(f"[!] Input file not found: {input_file}")
        exit(1)

    weights = DEFAULT_WEIGHTS.copy()
    if args.weights:
        try:
            custom = json.loads(args.weights)
            weights.update(custom)
        except json.JSONDecodeError:
            print("[!] Invalid JSON for --weights")
            exit(1)

    if args.optimize:
        optimize(input_file)
    else:
        calibrate(input_file, weights, args.output)

    if args.save and args.optimize:
        path = os.path.join(DATA_DIR, args.save)
        with open(path, "w") as f:
            json.dump({"weights": weights, "calibrated_at": datetime.now().isoformat()}, f, indent=2)
        print(f"\n  [v] Weights saved to {path}")
