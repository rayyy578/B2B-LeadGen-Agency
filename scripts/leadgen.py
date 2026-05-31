#!/usr/bin/env python3
"""
LeadGen Agency — Unified CLI
Orchestrates the entire lead generation workflow from one command.

Usage:
    python scripts/leadgen.py init --client "AcmeCorp" --tier growth
    python scripts/leadgen.py scrape --title CEO --industry software --limit 100
    python scripts/leadgen.py enrich --input data/prospects_*.csv
    python scripts/leadgen.py score --input data/enriched.csv
    python scripts/leadgen.py add --client "AcmeCorp" --file data/scored.csv
    python scripts/leadgen.py verify --input data/prospects.csv
    python scripts/leadgen.py report --client "AcmeCorp"
    python scripts/leadgen.py dashboard
    python scripts/leadgen.py pipeline
"""

import os
import sys
import subprocess
import argparse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")
DATA_DIR = os.path.join(BASE_DIR, "data")


def run_script(script_name: str, args: list = None):
    path = os.path.join(SCRIPTS_DIR, script_name)
    if not os.path.exists(path):
        print(f"[!] Script not found: {path}")
        return
    cmd = [sys.executable, path]
    if args:
        cmd.extend(args)
    print(f"\n[>] Running: python scripts/{script_name} {' '.join(args or [])}\n")
    result = subprocess.run(cmd, cwd=BASE_DIR)
    if result.returncode != 0:
        print(f"\n[!] Script exited with code {result.returncode}")
    return result.returncode


def cmd_init(args):
    return run_script("campaign_manager.py", ["--init", "--client", args.client, "--tier", args.tier or "growth"])


def cmd_scrape(args):
    apollo_args = ["--limit", str(args.limit or 50)]
    if args.title: apollo_args.extend(["--title", args.title])
    if args.industry: apollo_args.extend(["--industry", args.industry])
    if args.location: apollo_args.extend(["--location", args.location])
    if args.company_size: apollo_args.extend(["--company-size", args.company_size])
    if args.output: apollo_args.extend(["--output", args.output])
    return run_script("scrape_apollo.py", apollo_args)


def cmd_enrich(args):
    if not args.input:
        print("[!] No input file specified. Use --input.")
        return 1
    enrich_args = ["--input", args.input, "--output", args.output or "data/enriched.csv"]
    return run_script("enrich_clay.py", enrich_args)


def cmd_score(args):
    if not args.input:
        print("[!] No input file specified. Use --input.")
        return 1
    score_args = ["--input", args.input, "--output", args.output or "data/scored.csv"]
    return run_script("score_leads.py", score_args)


def cmd_verify(args):
    if not args.input:
        print("[!] No input file specified. Use --input.")
        return 1
    verify_args = ["--input", args.input, "--output", args.output or "data/verified.csv"]
    if args.workers: verify_args.extend(["--workers", str(args.workers)])
    return run_script("verify_emails.py", verify_args)


def cmd_add(args):
    if not args.client or not args.file:
        print("[!] Usage: leadgen.py add --client X --file data/scored.csv")
        return 1
    add_args = ["--add-leads", args.file, "--client", args.client]
    return run_script("campaign_manager.py", add_args)


def cmd_report(args):
    report_args = ["--client", args.client or ""]
    if args.all: report_args.append("--all")
    if args.week: report_args.extend(["--week", args.week])
    return run_script("generate_report.py", report_args)


def cmd_analyze(args):
    analyze_args = []
    if args.all: analyze_args.append("--all")
    if args.client: analyze_args.extend(["--client", args.client])
    if args.summary: analyze_args.append("--summary")
    if args.export: analyze_args.extend(["--export", args.export])
    return run_script("analyze_campaign.py", analyze_args)


def cmd_pipeline(args):
    print(f"\n{'='*55}")
    print(f"  LEAD GENERATION PIPELINE")
    print(f"{'='*55}")
    print(f"\n  Step 1: Define ICP + Init Client")
    print(f"    $ python scripts/leadgen.py init --client \"AcmeCorp\" --tier growth")
    print(f"\n  Step 2: Scrape Prospects")
    print(f"    $ python scripts/leadgen.py scrape --title CEO --limit 100")
    print(f"\n  Step 3: Enrich (optional)")
    print(f"    $ python scripts/leadgen.py enrich --input data/prospects_*.csv")
    print(f"\n  Step 4: Score & Segment")
    print(f"    $ python scripts/leadgen.py score --input data/enriched.csv")
    print(f"\n  Step 5: Verify Emails")
    print(f"    $ python scripts/leadgen.py verify --input data/prospects.csv")
    print(f"\n  Step 6: Add to Campaign")
    print(f"    $ python scripts/leadgen.py add --client \"AcmeCorp\" --file data/scored.csv")
    print(f"\n  Step 7: Launch Outreach (in Instantly)")
    print(f"    $ python scripts/leadgen.py report --client \"AcmeCorp\"")
    print(f"\n  Step 8: Analyze & Optimize")
    print(f"    $ python scripts/leadgen.py analyze --all --summary")
    print(f"\n{'='*55}\n")


def cmd_dashboard(args):
    import webbrowser
    dash_path = os.path.join(BASE_DIR, "dashboard", "index.html")
    abs_path = os.path.abspath(dash_path)
    if os.path.exists(abs_path):
        print(f"[*] Opening dashboard: file://{abs_path}")
        webbrowser.open(f"file://{abs_path}")
    else:
        print(f"[!] Dashboard not found: {abs_path}")


def cmd_onboard(args):
    return run_script("client_onboarding.py", [args.client] if args.client else [])


def cmd_build_sequence(args):
    seq_args = ["--client", args.client]
    if args.template: seq_args.extend(["--template", args.template])
    if args.output: seq_args.extend(["--output", args.output])
    return run_script("sequence_builder.py", seq_args)


def cmd_ab_test(args):
    test_args = ["--client", args.client]
    if args.variants: test_args.extend(["--variants", str(args.variants)])
    if args.days: test_args.extend(["--days", str(args.days)])
    return run_script("ab_test_runner.py", test_args)


def cmd_webhook(args):
    webhook_args = ["--port", str(args.port or 8080)]
    return run_script("webhook_server.py", webhook_args)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LeadGen Agency — Unified CLI")
    parser.add_argument("--debug", action="store_true", help="Enable debug output")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    p_init = subparsers.add_parser("init", help="Initialize a new client campaign")
    p_init.add_argument("--client", required=True)
    p_init.add_argument("--tier", choices=["starter", "growth", "scale"], default="growth")

    p_scrape = subparsers.add_parser("scrape", help="Scrape prospects from Apollo")
    p_scrape.add_argument("--title")
    p_scrape.add_argument("--industry")
    p_scrape.add_argument("--location")
    p_scrape.add_argument("--company-size")
    p_scrape.add_argument("--limit", type=int, default=50)
    p_scrape.add_argument("--output")

    p_enrich = subparsers.add_parser("enrich", help="Enrich prospects with Clay")
    p_enrich.add_argument("--input", required=True)
    p_enrich.add_argument("--output", default="data/enriched.csv")

    p_score = subparsers.add_parser("score", help="Score and segment leads")
    p_score.add_argument("--input", required=True)
    p_score.add_argument("--output", default="data/scored.csv")

    p_verify = subparsers.add_parser("verify", help="Verify email deliverability")
    p_verify.add_argument("--input", required=True)
    p_verify.add_argument("--output", default="data/verified.csv")
    p_verify.add_argument("--workers", type=int, default=5)

    p_add = subparsers.add_parser("add", help="Add scored leads to campaign")
    p_add.add_argument("--client", required=True)
    p_add.add_argument("--file", required=True)

    p_report = subparsers.add_parser("report", help="Generate weekly report")
    p_report.add_argument("--client")
    p_report.add_argument("--all", action="store_true")
    p_report.add_argument("--week")

    p_analyze = subparsers.add_parser("analyze", help="Analyze campaign performance")
    p_analyze.add_argument("--client")
    p_analyze.add_argument("--all", action="store_true")
    p_analyze.add_argument("--summary", action="store_true")
    p_analyze.add_argument("--export")

    p_pipeline = subparsers.add_parser("pipeline", help="Show full pipeline steps")

    p_dash = subparsers.add_parser("dashboard", help="Open HTML dashboard in browser")

    p_onboard = subparsers.add_parser("onboard", help="Interactive client onboarding wizard")
    p_onboard.add_argument("--client")

    p_seq = subparsers.add_parser("build-sequence", help="Build email sequence from templates")
    p_seq.add_argument("--client", required=True)
    p_seq.add_argument("--template")
    p_seq.add_argument("--output")

    p_ab = subparsers.add_parser("ab-test", help="Run A/B split test")
    p_ab.add_argument("--client", required=True)
    p_ab.add_argument("--variants", type=int, default=2)
    p_ab.add_argument("--days", type=int, default=14)

    p_webhook = subparsers.add_parser("webhook", help="Start webhook server for replies")
    p_webhook.add_argument("--port", type=int, default=8080)

    args = parser.parse_args()

    commands = {
        "init": cmd_init,
        "scrape": cmd_scrape,
        "enrich": cmd_enrich,
        "score": cmd_score,
        "verify": cmd_verify,
        "add": cmd_add,
        "report": cmd_report,
        "analyze": cmd_analyze,
        "pipeline": cmd_pipeline,
        "dashboard": cmd_dashboard,
        "onboard": cmd_onboard,
        "build-sequence": cmd_build_sequence,
        "ab-test": cmd_ab_test,
        "webhook": cmd_webhook,
    }

    cmd_func = commands.get(args.command)
    if cmd_func:
        sys.exit(cmd_func(args))
    else:
        print("LeadGen Agency — Unified CLI")
        print(f"\nUsage: python scripts/leadgen.py <command> [options]")
        print(f"\nCommands:")
        for name, func in commands.items():
            print(f"  {name:<20} {func.__doc__ or ''}")
        print(f"\nExample:")
        print(f"  python scripts/leadgen.py init --client \"AcmeCorp\" --tier growth")
        print(f"  python scripts/leadgen.py scrape --title CEO --limit 100")
        print(f"  python scripts/leadgen.py score --input data/enriched.csv")
        print(f"  python scripts/leadgen.py pipeline")
