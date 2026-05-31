#!/usr/bin/env python3
"""
Interactive Client Onboarding Wizard
Walks through setting up a new client: ICP definition, asset collection, campaign config.

Usage:
    python scripts/client_onboarding.py
    python scripts/client_onboarding.py "AcmeCorp"
"""

import os
import sys
import json
import csv
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))

try:
    from config import Config, client_path
    cfg = Config()
except ImportError:
    cfg = None


def ask(question: str, default: str = None) -> str:
    prompt = f"  [?] {question}"
    if default:
        prompt += f" [{default}]"
    prompt += ": "
    val = input(prompt).strip()
    return val if val else (default or "")


def ask_int(question: str, default: int = None) -> int:
    while True:
        val = ask(question, str(default) if default else None)
        if not val and default is not None:
            return default
        try:
            return int(val)
        except ValueError:
            print("      Please enter a number.")


def ask_choice(question: str, options: list, default: str = None) -> str:
    print(f"\n  [?] {question}")
    for i, opt in enumerate(options, 1):
        marker = " [default]" if opt == default else ""
        print(f"       {i}. {opt}{marker}")
    while True:
        val = input(f"  > ").strip()
        if not val and default:
            return default
        if val.isdigit() and 1 <= int(val) <= len(options):
            return options[int(val) - 1]
        if val in options:
            return val
        print(f"      Please choose 1-{len(options)} or a valid option.")


def collect_icp():
    print(f"\n{'='*50}")
    print("  STEP 1: Ideal Customer Profile (ICP)")
    print(f"{'='*50}")

    icp = {
        "target_industries": ask("Target industries (comma-separated)", "software, technology, IT services"),
        "company_size_min": ask_int("Min company size (employees)", 10),
        "company_size_max": ask_int("Max company size (employees)", 500),
        "target_titles": ask("Target job titles (comma-separated)", "CEO, Founder, VP Sales, Head of Growth"),
        "target_locations": ask("Target locations (comma-separated)", "United States, United Kingdom, Canada"),
        "revenue_min": ask("Min revenue ($)", "1M"),
        "revenue_max": ask("Max revenue ($)", "50M"),
        "technologies": ask("Tech stack signals (comma-separated)", ""),
        "exclude_industries": ask("Exclude industries (comma-separated)", ""),
        "decision_maker_only": ask_choice("Only target decision-makers?", ["yes", "no"], "yes"),
    }
    return icp


def collect_assets():
    print(f"\n{'='*50}")
    print("  STEP 2: Client Assets")
    print(f"{'='*50}")

    assets = {
        "company_description": ask("Company description (1-2 sentences)"),
        "unique_value_prop": ask("Unique value proposition"),
        "case_study_1_title": ask("Case study 1: title/headline"),
        "case_study_1_result": ask("Case study 1: result (e.g., '2x revenue')"),
        "case_study_2_title": ask("Case study 2: title/headline"),
        "case_study_2_result": ask("Case study 2: result"),
        "testimonial_quote": ask("Client testimonial quote"),
        "common_objection_1": ask("Common objection #1"),
        "common_objection_rebuttal_1": ask("  Rebuttal #1"),
        "common_objection_2": ask("Common objection #2"),
        "common_objection_rebuttal_2": ask("  Rebuttal #2"),
        "pricing_tier": ask_choice("Pricing tier for outreach?", ["starter", "growth", "scale"], "growth"),
        "monthly_budget": ask("Monthly retainer ($)", "2000"),
    }
    return assets


def collect_campaign_config():
    print(f"\n{'='*50}")
    print("  STEP 3: Campaign Configuration")
    print(f"{'='*50}")

    config = {
        "leads_per_month": ask_int("Leads to deliver per month", 150),
        "emails_per_day": ask_int("Max emails per day", 30),
        "warmup_days": ask_int("Email warmup days", 14),
        "channels": ask("Channels to use (comma-separated)", "email, linkedin"),
        "linkedin_connection_notes": ask("LinkedIn connection note template"),
        "schedule_timezone": ask("Target timezone for sends", "America/New_York"),
        "send_window_start": ask("Send window start (hour, 0-23)", "8"),
        "send_window_end": ask("Send window end (hour, 0-23)", "17"),
        "reply_monitoring": ask_choice("Monitor replies in real-time?", ["yes", "no"], "yes"),
        "report_day": ask_choice("Weekly report day?", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "Friday"),
    }
    return config


def save_onboarding(client_name: str, icp: dict, assets: dict, campaign_cfg: dict):
    safe_name = client_name.lower().replace(" ", "_").replace("'", "")
    onboarding = {
        "client": client_name,
        "created_at": datetime.now().isoformat(),
        "icp": icp,
        "assets": assets,
        "campaign_config": campaign_cfg,
    }

    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, f"{safe_name}_onboarding.json")
    with open(path, "w") as f:
        json.dump(onboarding, f, indent=2)

    leads_path = client_path(client_name, "leads")
    if not os.path.exists(leads_path):
        with open(leads_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["first_name","last_name","title","company","email","linkedin_url","score","segment","status","date_added"])

    outreach_path = client_path(client_name, "outreach")
    if not os.path.exists(outreach_path):
        with open(outreach_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["date","email","action","status","notes"])

    print(f"\n  [v] Onboarding saved: {path}")
    print(f"  [v] Leads CSV: {leads_path}")
    print(f"  [v] Outreach log: {outreach_path}")


def generate_campaign_startup(client_name: str):
    safe_name = client_name.lower().replace(" ", "_").replace("'", "")
    return {
        "client": client_name,
        "tier": "growth",
        "status": "active",
        "created": datetime.now().isoformat(),
        "leads_delivered_this_month": 0,
        "leads_in_pipeline": 0,
        "replies_received": 0,
        "meetings_booked": 0,
        "campaigns_run": 0,
        "current_month": datetime.now().strftime("%Y-%m"),
        "leads_file": client_path(client_name, "leads"),
        "outreach_log": client_path(client_name, "outreach"),
    }


if __name__ == "__main__":
    print(f"\n{'='*55}")
    print(f"  LEADGEN AGENCY — CLIENT ONBOARDING")
    print(f"{'='*55}")

    client_name = sys.argv[1] if len(sys.argv) > 1 else ask("Client company name")
    if not client_name:
        print("[!] Client name is required.")
        sys.exit(1)

    print(f"\n  Starting onboarding for: {client_name}\n")

    icp = collect_icp()
    assets = collect_assets()
    campaign_cfg = collect_campaign_config()

    print(f"\n{'='*55}")
    print(f"  SUMMARY")
    print(f"{'='*55}")
    print(f"\n  Client:  {client_name}")
    print(f"  Tier:    {assets['pricing_tier']} (${assets['monthly_budget']}/mo)")
    print(f"  Leads/mo: {campaign_cfg['leads_per_month']}")
    print(f"  Channels: {campaign_cfg['channels']}")
    print(f"  Targets:  {icp['target_titles']}")
    print(f"  Industries: {icp['target_industries']}")
    print(f"  Locations: {icp['target_locations']}")

    confirm = ask_choice("\n  Save and initialize campaign?", ["yes", "no"], "yes")
    if confirm == "yes":
        save_onboarding(client_name, icp, assets, campaign_cfg)

        from campaign_manager import init_campaign
        tier_map = {"starter": "starter", "growth": "growth", "scale": "scale"}
        init_campaign(client_name, tier_map.get(assets.get("pricing_tier", "growth"), "growth"))

        print(f"\n  [v] Campaign initialized for {client_name}")
        print(f"\n  Next steps:")
        print(f"    python scripts/leadgen.py scrape --title CEO --industry software --limit 50")
        print(f"    python scripts/leadgen.py score --input data/enriched.csv")
        print(f"    python scripts/leadgen.py add --client \"{client_name}\" --file data/scored.csv")
        print(f"\n  Done! Welcome, {client_name}.")
    else:
        print("\n  Onboarding cancelled. No files saved.")
