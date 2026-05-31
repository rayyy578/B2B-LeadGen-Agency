"""
Full Data Export/Import Utility
Exports all campaign data to a portable format and imports from it.

Usage:
    python scripts/export_import.py export --output leadgen_export.json
    python scripts/export_import.py import --input leadgen_export.json
    python scripts/export_import.py export --client "AcmeCorp" --format csv
    python scripts/export_import.py list
"""

import os
import csv
import json
import zipfile
import argparse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")


def collect_client_data(client: str) -> dict:
    safe = client.lower().replace(" ", "_").replace("'", "")
    data = {"client": client, "exported_at": datetime.now().isoformat()}

    leads_file = os.path.join(DATA_DIR, f"{safe}_leads.csv")
    if os.path.exists(leads_file):
        with open(leads_file, "r", encoding="utf-8") as f:
            data["leads"] = list(csv.DictReader(f))
    else:
        data["leads"] = []

    outreach_file = os.path.join(DATA_DIR, f"{safe}_outreach_log.csv")
    if os.path.exists(outreach_file):
        with open(outreach_file, "r", encoding="utf-8") as f:
            data["outreach_log"] = list(csv.DictReader(f))
    else:
        data["outreach_log"] = []

    li_file = os.path.join(DATA_DIR, f"{safe}_linkedin.csv")
    if os.path.exists(li_file):
        with open(li_file, "r", encoding="utf-8") as f:
            data["linkedin_tracker"] = list(csv.DictReader(f))

    onboarding_file = os.path.join(DATA_DIR, f"{safe}_onboarding.json")
    if os.path.exists(onboarding_file):
        with open(onboarding_file, "r") as f:
            data["onboarding"] = json.load(f)

    return data


def export_all(output: str = None, client: str = None):
    if not output:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output = os.path.join(DATA_DIR, f"leadgen_export_{ts}.json")

    export_data = {
        "exported_at": datetime.now().isoformat(),
        "version": "1.0.0",
        "clients": {},
    }

    campaigns_file = os.path.join(DATA_DIR, "campaigns.json")
    if os.path.exists(campaigns_file):
        with open(campaigns_file, "r") as f:
            campaigns = json.load(f)

        for cname, camp in campaigns.items():
            if client and cname != client:
                continue
            export_data["clients"][cname] = {
                "campaign": camp,
                "data": collect_client_data(cname),
            }

    with open(output, "w", encoding="utf-8") as f:
        json.dump(export_data, f, indent=2, default=str)

    total_leads = sum(len(c["data"]["leads"]) for c in export_data["clients"].values())
    total_outreach = sum(len(c["data"]["outreach_log"]) for c in export_data["clients"].values())
    print(f"[v] Export complete: {output}")
    print(f"    Clients: {len(export_data['clients'])}")
    print(f"    Leads: {total_leads}")
    print(f"    Outreach entries: {total_outreach}")


def export_csv_format(client: str, output_dir: str = None):
    safe = client.lower().replace(" ", "_").replace("'", "")

    if not output_dir:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.join(DATA_DIR, f"export_{safe}_{ts}")

    os.makedirs(output_dir, exist_ok=True)
    data = collect_client_data(client)

    if data["leads"]:
        path = os.path.join(output_dir, "leads.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=data["leads"][0].keys())
            w.writeheader()
            w.writerows(data["leads"])
        print(f"  [v] Leads: {path} ({len(data['leads'])} records)")

    if data["outreach_log"]:
        path = os.path.join(output_dir, "outreach_log.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=data["outreach_log"][0].keys())
            w.writeheader()
            w.writerows(data["outreach_log"])
        print(f"  [v] Outreach: {path} ({len(data['outreach_log'])} records)")

    print(f"[v] CSV export for {client}: {output_dir}")


def import_data(input_file: str):
    if not os.path.exists(input_file):
        print(f"[!] File not found: {input_file}")
        return

    with open(input_file, "r", encoding="utf-8") as f:
        export_data = json.load(f)

    print(f"[*] Importing from: {input_file}")
    print(f"    Clients: {len(export_data.get('clients', {}))}")

    campaigns_file = os.path.join(DATA_DIR, "campaigns.json")
    campaigns = {}
    if os.path.exists(campaigns_file):
        with open(campaigns_file, "r") as f:
            campaigns = json.load(f)

    for cname, cdata in export_data.get("clients", {}).items():
        if cname in campaigns:
            print(f"  [!] Skipping {cname} (already exists)")
            continue

        # Restore campaign
        if "campaign" in cdata:
            campaigns[cname] = cdata["campaign"]
            print(f"  [v] Campaign: {cname}")

        # Restore leads
        client_data = cdata.get("data", {})
        if client_data.get("leads"):
            safe = cname.lower().replace(" ", "_").replace("'", "")
            path = os.path.join(DATA_DIR, f"{safe}_leads.csv")
            with open(path, "w", newline="", encoding="utf-8") as f:
                rows = client_data["leads"]
                if rows:
                    w = csv.DictWriter(f, fieldnames=rows[0].keys())
                    w.writeheader()
                    w.writerows(rows)
            print(f"  [v] Leads: {len(rows)} records")

        if client_data.get("outreach_log"):
            safe = cname.lower().replace(" ", "_").replace("'", "")
            path = os.path.join(DATA_DIR, f"{safe}_outreach_log.csv")
            with open(path, "w", newline="", encoding="utf-8") as f:
                rows = client_data["outreach_log"]
                if rows:
                    w = csv.DictWriter(f, fieldnames=rows[0].keys())
                    w.writeheader()
                    w.writerows(rows)
            print(f"  [v] Outreach: {len(rows)} records")

        if client_data.get("onboarding"):
            safe = cname.lower().replace(" ", "_").replace("'", "")
            path = os.path.join(DATA_DIR, f"{safe}_onboarding.json")
            with open(path, "w") as f:
                json.dump(client_data["onboarding"], f, indent=2)
            print(f"  [v] Onboarding config restored")

    with open(campaigns_file, "w") as f:
        json.dump(campaigns, f, indent=2)

    print(f"\n[v] Import complete! {len(export_data.get('clients', {}))} clients restored.")


def list_exports():
    exports = []
    for fname in os.listdir(DATA_DIR):
        if fname.startswith("leadgen_export_") and fname.endswith(".json"):
            fpath = os.path.join(DATA_DIR, fname)
            size = os.path.getsize(fpath) / 1024
            mtime = datetime.fromtimestamp(os.path.getmtime(fpath))
            exports.append((fname, size, mtime))

    if not exports:
        print("[!] No exports found")
        return

    print(f"\nExports:")
    for name, size, mtime in sorted(exports, reverse=True):
        print(f"  {name:<50} {size:>8.1f} KB  {mtime.strftime('%Y-%m-%d %H:%M')}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Data Export/Import")
    parser.add_argument("action", choices=["export", "import", "list", "export-csv"], help="Action")
    parser.add_argument("--input", help="Import file path")
    parser.add_argument("--output", help="Export file path")
    parser.add_argument("--client", help="Client name (for single client export)")
    parser.add_argument("--format", choices=["json", "csv"], default="json", help="Export format")
    args = parser.parse_args()

    if args.action == "export":
        if args.format == "csv" and args.client:
            export_csv_format(args.client, args.output)
        else:
            export_all(args.output, args.client)

    elif args.action == "import":
        if not args.input:
            print("[!] Provide --input file")
            exit(1)
        import_data(args.input)

    elif args.action == "list":
        list_exports()

    elif args.action == "export-csv":
        if not args.client:
            print("[!] Provide --client")
            exit(1)
        export_csv_format(args.client, args.output)
