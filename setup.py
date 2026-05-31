#!/usr/bin/env python3
"""Setup script for LeadGen Agency. Installs dependencies and initializes the project."""

import os
import sys
import json
import csv
import shutil
import subprocess
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SCRIPTS_DIR = BASE_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))


def print_banner():
    print(f"""
{'='*55}
  LEADGEN AGENCY — SETUP
{'='*55}
""")


def check_python():
    print("[*] Checking Python version...")
    if sys.version_info < (3, 8):
        print("[!] Python 3.8+ required. You have", sys.version)
        sys.exit(1)
    print(f"    Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} — OK")


def install_dependencies():
    print("\n[*] Installing Python dependencies...")
    req_file = BASE_DIR / "requirements.txt"
    if req_file.exists():
        result = subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(req_file)],
                               capture_output=True, text=True)
        if result.returncode == 0:
            print("    Dependencies installed successfully")
        else:
            print(f"    Warning: pip install had issues: {result.stderr[:200]}")
    else:
        print("    No requirements.txt found, skipping")

    try:
        import requests
        print("    requests: available")
    except ImportError:
        print("    Installing requests...")
        subprocess.run([sys.executable, "-m", "pip", "install", "requests"], check=False)

    for pkg in ["flask", "gunicorn"]:
        try:
            __import__(pkg)
            print(f"    {pkg}: available")
        except ImportError:
            print(f"    {pkg}: optional — install with: pip install {pkg}")


def setup_directories():
    print("\n[*] Creating directory structure...")
    dirs = [
        "data/sequences", "logs", "reports", "invoices",
        "dashboard/clients",
    ]
    for d in dirs:
        path = BASE_DIR / d
        path.mkdir(parents=True, exist_ok=True)
        print(f"    {d}/")


def init_env_file():
    print("\n[*] Setting up .env file...")
    env_path = BASE_DIR / ".env"
    env_example = BASE_DIR / ".env.example"

    if env_path.exists():
        print("    .env already exists — skipping")
        return

    if env_example.exists():
        shutil.copy(str(env_example), str(env_path))
        print("    Created .env from .env.example")
        print("    [!] Edit .env to add your API keys:")
        print("        APOLLO_API_KEY=your_key_here")
        print("        CLAY_API_KEY=your_key_here")
    else:
        with open(env_path, "w") as f:
            f.write("# LeadGen Agency Configuration\n")
            f.write("APOLLO_API_KEY=\n")
            f.write("CLAY_API_KEY=\n")
            f.write("INSTANTLY_API_KEY=\n")
            f.write("LINKEDIN_SESSION_COOKIE=\n")
            f.write("SENDER_EMAIL=\n")
            f.write("SENDER_NAME=\n")
            f.write("DEFAULT_TIER=growth\n")
        print("    Created empty .env file")
        print("    [!] Edit .env to add your API keys")


def init_sample_data():
    print("\n[*] Initializing sample campaign data...")

    campaigns_file = DATA_DIR / "campaigns.json"
    if campaigns_file.exists():
        print("    campaigns.json already exists — skipping")
        return

    sample_campaign = {
        "Demo Agency": {
            "client": "Demo Agency",
            "tier": "growth",
            "status": "active",
            "created": datetime.now().isoformat(),
            "lead_limit": 150,
            "leads_delivered_this_month": 0,
            "leads_in_pipeline": 0,
            "replies_received": 0,
            "meetings_booked": 0,
            "campaigns_run": 0,
            "current_month": datetime.now().strftime("%Y-%m"),
            "leads_file": str(DATA_DIR / "demo_agency_leads.csv"),
            "outreach_log": str(DATA_DIR / "demo_agency_outreach_log.csv"),
        }
    }

    with open(campaigns_file, "w") as f:
        json.dump(sample_campaign, f, indent=2)
    print("    Created sample campaign: Demo Agency")

    leads_file = DATA_DIR / "demo_agency_leads.csv"
    if not leads_file.exists():
        with open(leads_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["first_name","last_name","title","company","email","linkedin_url","score","segment","status","date_added"])
            samples = [
                ["Jane","Doe","CEO","Acme Software","jane@acmesoftware.com","https://linkedin.com/in/janedoe","85","Hot","added","2026-05-28"],
                ["John","Smith","VP Sales","Beta Services","john@betaservices.com","https://linkedin.com/in/johnsmith","72","Hot","added","2026-05-28"],
                ["Alice","Johnson","Founder","Gamma Agency","alice@gammaagency.com","","55","Warm","added","2026-05-28"],
                ["Bob","Williams","CTO","Delta Tech","bob@deltatech.com","https://linkedin.com/in/bobw","45","Warm","added","2026-05-27"],
            ]
            writer.writerows(samples)
        print(f"    Created sample leads file ({len(samples)} leads)")

    outreach_file = DATA_DIR / "demo_agency_outreach_log.csv"
    if not outreach_file.exists():
        with open(outreach_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["date","email","action","status","notes"])
            writer.writerows([
                ["2026-05-29 10:00","jane@acmesoftware.com","sent","done","Email 1 sent"],
                ["2026-05-29 10:05","john@betaservices.com","sent","done","Email 1 sent"],
                ["2026-05-30 14:30","john@betaservices.com","replied","webhook","Interested in demo"],
            ])
        print("    Created sample outreach log")


def init_gitignore():
    print("\n[*] Checking .gitignore...")
    gi = BASE_DIR / ".gitignore"
    if gi.exists():
        print("    .gitignore already exists")
    else:
        content = """# API keys
.env
*.env
# Sensitive data
data/campaigns.json
data/*_leads.csv
data/*_outreach_log.csv
# Reports
reports/
invoices/
logs/
# Python
__pycache__/
*.pyc
.venv/
venv/
# IDE
.vscode/
.idea/
"""
        with open(gi, "w") as f:
            f.write(content)
        print("    Created .gitignore")


def final_message():
    print(f"""
{'='*55}
  SETUP COMPLETE
{'='*55}

  Next steps:
    1. Edit .env with your API keys
    2. Run the interactive onboarding:
       python scripts/client_onboarding.py

    3. Or use the unified CLI:
       python scripts/leadgen.py --help

    4. Start scraping prospects:
       python scripts/leadgen.py scrape --title CEO --limit 50

    5. Open the dashboard:
       python scripts/leadgen.py dashboard

  Quick start:
    python scripts/leadgen.py init --client "MyFirstClient" --tier growth
    python scripts/leadgen.py scrape --title CEO --limit 100
    python scripts/leadgen.py score --input data/enriched.csv
    python scripts/leadgen.py add --client "MyFirstClient" --file data/scored.csv

  API server:
    python api/server.py

  Webhook server:
    python scripts/webhook_server.py --port 8080

  Happy lead gen!
""")


if __name__ == "__main__":
    print_banner()
    check_python()
    setup_directories()
    install_dependencies()
    init_env_file()
    init_sample_data()
    init_gitignore()
    final_message()
