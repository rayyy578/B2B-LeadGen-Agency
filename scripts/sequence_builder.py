"""
Email Sequence Builder
Generates Instantly-ready email sequences from templates.
Replaces variables with client-specific data and creates ready-to-upload CSV.

Usage:
    python scripts/sequence_builder.py --client "AcmeCorp" --output data/sequences/acme_sequence.csv
    python scripts/sequence_builder.py --client "AcmeCorp" --preview
"""

import os
import csv
import json
import re
import argparse
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates", "email")


DEFAULT_SEQUENCE = [
    {"day": 0, "template": "01_cold_email.md", "label": "Cold Outreach"},
    {"day": 5, "template": "02_follow_up_social_proof.md", "label": "Social Proof"},
    {"day": 10, "template": "03_direct_offer.md", "label": "Direct Offer"},
    {"day": 14, "template": "04_breakup.md", "label": "Breakup"},
]

SUBJECT_VARIANTS = {
    "01_cold_email.md": [
        "Quick idea for {company}",
        "{first_name} — a new approach to lead gen",
        "{company} \u00d7 outbound growth",
        "{first_name}, quick question",
        "Idea for scaling {company}",
    ],
    "02_follow_up_social_proof.md": [
        "{first_name}, here\u2019s what {client_name} achieved",
        "6 meetings in 30 days \u2014 free breakdown",
        "{first_name}, proof this works",
        "Case study: {client_name}",
    ],
    "03_direct_offer.md": [
        "{first_name}, free pilot \u2014 25 leads for {company}",
        "Let me prove it (no cost)",
        "Free lead list for {company}",
        "Quick proposal for {first_name}",
    ],
    "04_breakup.md": [
        "Should I close your file, {first_name}?",
        "{first_name}, last email",
        "Wrapping up \u2014 {company}",
        "Closing the loop",
    ],
}


def load_template(filename: str) -> str:
    path = os.path.join(TEMPLATES_DIR, filename)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return f"<!-- Template {filename} not found -->"


def find_variables(text: str) -> list:
    return list(set(re.findall(r"\{(\w+)\}", text)))


def get_client_data(client: str) -> dict:
    safe_name = client.lower().replace(" ", "_").replace("'", "")
    path = os.path.join(DATA_DIR, f"{safe_name}_onboarding.json")
    data = {"client_name": client, "company": "{company}", "first_name": "{first_name}", "tier_price": "$2,000"}
    if os.path.exists(path):
        with open(path, "r") as f:
            onboarding = json.load(f)
            assets = onboarding.get("assets", {})
            data["company"] = "{company}"
            data["first_name"] = "{first_name}"
            data["client_name"] = client
            data["tier_price"] = f"${assets.get('monthly_budget', '2,000')}"
            data["client_case_study"] = f"{assets.get('case_study_1_title', 'Client success story')} \u2014 {assets.get('case_study_1_result', '')}"
            data["company_description"] = assets.get("company_description", "")
            data["unique_value_prop"] = assets.get("unique_value_prop", "")
            data["testimonial_quote"] = assets.get("testimonial_quote", "")
    return data


def build_sequence(
    client: str,
    template_order: list = None,
    output: str = None,
    preview: bool = False,
):
    templates = template_order or DEFAULT_SEQUENCE
    client_data = get_client_data(client)

    required_vars = set()
    for step in templates:
        content = load_template(step["template"])
        required_vars.update(find_variables(content))
        for subjects in SUBJECT_VARIANTS.get(step["template"], []):
            required_vars.update(find_variables(subjects))

    if preview:
        print(f"\n{'='*55}")
        print(f"  SEQUENCE PREVIEW \u2014 {client}")
        print(f"{'='*55}")
        print(f"\n  Variables needed: {', '.join(sorted(required_vars))}")
        print(f"\n  Client data loaded:")
        for k, v in client_data.items():
            print(f"    {k}: {v}")
        print()

    sequence_rows = []
    for step in templates:
        day = step["day"]
        template_file = step["template"]
        label = step["label"]
        content = load_template(template_file)
        subjects = SUBJECT_VARIANTS.get(template_file, ["Follow-up for {company}"])

        if preview:
            send_date = (datetime.now() + timedelta(days=day)).strftime("%a %b %d")
            print(f"  Day {day:>2} ({send_date}): {label}")
            print(f"    Template: {template_file}")
            print(f"    Subjects ({len(subjects)} variants):")
            for s in subjects[:2]:
                filled = s.format(**client_data).replace("{company}", "{{company}}").replace("{first_name}", "{{first_name}}")
                print(f"      \u2022 {filled}")
            if len(subjects) > 2:
                print(f"      \u2022 ... and {len(subjects)-2} more")
            print()

        sequence_rows.append({
            "day": day,
            "template": template_file,
            "label": label,
            "subject_variants": "||".join(subjects),
            "body_template": content,
        })

    if output:
        os.makedirs(os.path.dirname(output) or "data/sequences", exist_ok=True)

        csv_path = output.replace(".csv", "") + ".csv" if not output.endswith(".csv") else output
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["day", "template", "label", "subject_variants", "body_template"])
            writer.writeheader()
            writer.writerows(sequence_rows)
        print(f"  [v] Sequence saved: {csv_path}")

        json_path = csv_path.replace(".csv", ".json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(sequence_rows, f, indent=2)
        print(f"  [v] JSON saved: {json_path}")

        print(f"\n  [{len(sequence_rows)}-step sequence ready for {client}]")

        return csv_path

    return sequence_rows


def list_available_templates():
    templates = []
    if os.path.exists(TEMPLATES_DIR):
        for f in sorted(os.listdir(TEMPLATES_DIR)):
            if f.endswith(".md") and not f.startswith("_"):
                templates.append(f)
    return templates


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Email Sequence Builder")
    parser.add_argument("--client", required=True, help="Client name")
    parser.add_argument("--template", nargs="+", help="Template files in order (default: standard 4-step)")
    parser.add_argument("--output", help="Output CSV path")
    parser.add_argument("--preview", action="store_true", help="Preview sequence without saving")
    parser.add_argument("--list-templates", action="store_true", help="List available templates")
    args = parser.parse_args()

    if args.list_templates:
        print(f"\nAvailable templates in {TEMPLATES_DIR}:")
        for t in list_available_templates():
            print(f"  \u2022 {t}")
        print()
        exit(0)

    template_order = None
    if args.template:
        template_order = []
        for i, t in enumerate(args.template):
            template_order.append({"day": i * 4, "template": t, "label": t.replace(".md","").replace("_"," ").title()})

    build_sequence(
        client=args.client,
        template_order=template_order,
        output=args.output,
        preview=args.preview,
    )
