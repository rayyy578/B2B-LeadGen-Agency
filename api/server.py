"""
LeadGen Agency REST API
Provides programmatic access to all system functions via HTTP.

Usage:
    python api/server.py
    python api/server.py --port 5000 --debug

Endpoints:
    GET    /health                  — API health check
    GET    /campaigns               — List all campaigns
    GET    /campaigns/<client>      — Get single campaign
    POST   /campaigns               — Create new campaign
    GET    /campaigns/<client>/leads — Get leads for a client
    POST   /campaigns/<client>/leads — Add leads to a client
    GET    /campaigns/<client>/metrics — Campaign metrics
    POST   /scrape                  — Trigger scrape job
    POST   /score                   — Trigger scoring job
    POST   /report                  — Generate report
    POST   /webhook                 — Receive webhook events
"""

import os
import sys
import json
import csv
import argparse
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))

DATA_DIR = os.path.join(BASE_DIR, "data")
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")


def json_response(handler, data, status=200):
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
    handler.end_headers()
    handler.wfile.write(json.dumps(data, indent=2).encode())


def error_response(handler, message, status=400):
    json_response(handler, {"error": message}, status)


def parse_body(handler):
    length = int(handler.headers.get("Content-Length", 0))
    if length == 0:
        return {}
    raw = handler.rfile.read(length).decode()
    ct = handler.headers.get("Content-Type", "")
    if "application/json" in ct:
        return json.loads(raw)
    return parse_qs(raw)


class LeadGenAPI(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"  [API] {ts} {args[0]} {args[1]}")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def _route(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        method = self.command

        if path == "/health" or path == "/":
            return self._health()

        if path == "/campaigns":
            if method == "GET":
                return self._list_campaigns()
            elif method == "POST":
                return self._create_campaign()

        parts = path.split("/")
        if len(parts) == 3 and parts[1] == "campaigns":
            client = parts[2]
            if method == "GET":
                return self._get_campaign(client)

        if len(parts) == 4 and parts[1] == "campaigns" and parts[3] == "leads":
            client = parts[2]
            if method == "GET":
                return self._get_leads(client)
            elif method == "POST":
                return self._add_leads(client)

        if len(parts) == 4 and parts[1] == "campaigns" and parts[3] == "metrics":
            client = parts[2]
            if method == "GET":
                return self._get_metrics(client)

        if path == "/scrape" and method == "POST":
            return self._trigger_scrape()

        if path == "/score" and method == "POST":
            return self._trigger_score()

        if path == "/report" and method == "POST":
            return self._trigger_report()

        if path == "/webhook" and method == "POST":
            return self._receive_webhook()

        error_response(self, f"Not found: {method} {path}", 404)

    def _health(self):
        json_response(self, {
            "service": "LeadGen Agency API",
            "version": "1.0.0",
            "status": "running",
            "time": datetime.now().isoformat(),
            "endpoints": [
                "GET  /campaigns",
                "POST /campaigns",
                "GET  /campaigns/<client>",
                "GET  /campaigns/<client>/leads",
                "POST /campaigns/<client>/leads",
                "GET  /campaigns/<client>/metrics",
                "POST /scrape",
                "POST /score",
                "POST /report",
                "POST /webhook",
            ],
        })

    def _load_campaigns(self):
        path = os.path.join(DATA_DIR, "campaigns.json")
        if os.path.exists(path):
            with open(path, "r") as f:
                return json.load(f)
        return {}

    def _save_campaigns(self, campaigns):
        path = os.path.join(DATA_DIR, "campaigns.json")
        with open(path, "w") as f:
            json.dump(campaigns, f, indent=2)

    def _list_campaigns(self):
        campaigns = self._load_campaigns()
        summary = {}
        for name, c in campaigns.items():
            summary[name] = {
                "tier": c.get("tier", "growth"),
                "status": c.get("status", "active"),
                "leads": c.get("leads_delivered_this_month", 0),
                "replies": c.get("replies_received", 0),
                "meetings": c.get("meetings_booked", 0),
            }
        json_response(self, summary)

    def _get_campaign(self, client):
        campaigns = self._load_campaigns()
        if client not in campaigns:
            return error_response(self, f"Campaign not found: {client}", 404)
        json_response(self, campaigns[client])

    def _create_campaign(self):
        data = parse_body(self)
        client = data.get("client")
        tier = data.get("tier", "growth")
        if not client:
            return error_response(self, "client is required")

        campaigns = self._load_campaigns()
        if client in campaigns:
            return error_response(self, f"Campaign already exists: {client}", 409)

        lead_limits = {"starter": 50, "growth": 150, "scale": 300}
        campaigns[client] = {
            "client": client,
            "tier": tier,
            "status": "active",
            "created": datetime.now().isoformat(),
            "lead_limit": lead_limits.get(tier, 150),
            "leads_delivered_this_month": 0,
            "replies_received": 0,
            "meetings_booked": 0,
        }
        self._save_campaigns(campaigns)

        safe = client.lower().replace(" ", "_").replace("'", "")
        for fname in [f"{safe}_leads.csv", f"{safe}_outreach_log.csv"]:
            path = os.path.join(DATA_DIR, fname)
            if not os.path.exists(path):
                with open(path, "w", newline="", encoding="utf-8") as f:
                    pass

        json_response(self, campaigns[client], 201)

    def _get_leads(self, client):
        safe = client.lower().replace(" ", "_").replace("'", "")
        path = os.path.join(DATA_DIR, f"{safe}_leads.csv")
        if not os.path.exists(path):
            return json_response(self, [])

        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            leads = list(reader)

        json_response(self, leads)

    def _add_leads(self, client):
        data = parse_body(self)
        leads = data.get("leads", [])
        if not leads:
            return error_response(self, "leads array is required")

        safe = client.lower().replace(" ", "_").replace("'", "")
        path = os.path.join(DATA_DIR, f"{safe}_leads.csv")
        fieldnames = ["first_name","last_name","title","company","email","linkedin_url","score","segment","status","date_added"]

        write_header = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if write_header:
                writer.writeheader()
            for lead in leads:
                lead.setdefault("date_added", datetime.now().strftime("%Y-%m-%d"))
                lead.setdefault("status", "added")
                writer.writerow({k: lead.get(k, "") for k in fieldnames})

        campaigns = self._load_campaigns()
        if client in campaigns:
            campaigns[client]["leads_delivered_this_month"] = campaigns[client].get("leads_delivered_this_month", 0) + len(leads)
            self._save_campaigns(campaigns)

        json_response(self, {"added": len(leads), "client": client})

    def _get_metrics(self, client):
        campaigns = self._load_campaigns()
        if client not in campaigns:
            return error_response(self, f"Campaign not found: {client}", 404)

        safe = client.lower().replace(" ", "_").replace("'", "")
        leads_path = os.path.join(DATA_DIR, f"{safe}_leads.csv")
        outreach_path = os.path.join(DATA_DIR, f"{safe}_outreach_log.csv")

        total_sent = 0
        total_replied = 0
        total_bounced = 0
        total_meetings = 0
        total_unsub = 0

        if os.path.exists(outreach_path):
            with open(outreach_path, "r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    action = row.get("action", "")
                    if action == "sent": total_sent += 1
                    elif action == "replied": total_replied += 1
                    elif action == "bounced": total_bounced += 1
                    elif action == "meeting_booked": total_meetings += 1
                    elif action == "unsubscribed": total_unsub += 1

        total_leads = 0
        segments = {"Hot": 0, "Warm": 0, "Cold": 0}
        if os.path.exists(leads_path):
            with open(leads_path, "r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    total_leads += 1
                    seg = row.get("segment", "")
                    if seg in segments:
                        segments[seg] += 1

        json_response(self, {
            "client": client,
            "total_leads": total_leads,
            "emails_sent": total_sent,
            "replies": total_replied,
            "bounces": total_bounced,
            "unsubscribes": total_unsub,
            "meetings_booked": total_meetings,
            "reply_rate_pct": round((total_replied / max(total_sent, 1)) * 100, 2),
            "bounce_rate_pct": round((total_bounced / max(total_sent, 1)) * 100, 2),
            "meeting_rate_pct": round((total_meetings / max(total_sent, 1)) * 100, 2),
            "leads_by_segment": segments,
            "campaign": campaigns.get(client, {}),
        })

    def _trigger_scrape(self):
        data = parse_body(self)
        title = data.get("title", "CEO")
        limit = data.get("limit", 50)
        json_response(self, {
            "message": "Scrape triggered",
            "command": f"python scripts/scrape_apollo.py --title '{title}' --limit {limit}",
            "note": "Run manually or set up cron for automation",
        })

    def _trigger_score(self):
        data = parse_body(self)
        input_file = data.get("input", "data/enriched.csv")
        json_response(self, {
            "message": "Scoring triggered",
            "command": f"python scripts/score_leads.py --input {input_file}",
        })

    def _trigger_report(self):
        data = parse_body(self)
        client = data.get("client", "")
        json_response(self, {
            "message": "Report generation triggered",
            "command": f"python scripts/generate_report.py --client '{client}'",
        })

    def _receive_webhook(self):
        data = parse_body(self)
        event_type = data.get("event", data.get("type", "unknown"))
        email = data.get("email", data.get("from_email", ""))
        print(f"    [Webhook] {event_type} from {email}")

        for client_file in os.listdir(DATA_DIR):
            if client_file.endswith("_leads.csv"):
                leads_path = os.path.join(DATA_DIR, client_file)
                with open(leads_path, "r", encoding="utf-8") as f:
                    for row in csv.DictReader(f):
                        if row.get("email", "").strip().lower() == email.lower():
                            safe_client = client_file.replace("_leads.csv", "")
                            log_path = os.path.join(DATA_DIR, f"{safe_client}_outreach_log.csv")
                            with open(log_path, "a", newline="", encoding="utf-8") as lf:
                                writer = csv.writer(lf)
                                writer.writerow([datetime.now().isoformat(), email, event_type, "webhook", json.dumps(data)])
                            break

        json_response(self, {"status": "received", "event": event_type, "email": email})

    def do_GET(self):
        self._route()

    def do_POST(self):
        self._route()

    def do_PUT(self):
        self._route()

    def do_DELETE(self):
        self._route()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LeadGen Agency REST API")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    server = HTTPServer((args.host, args.port), LeadGenAPI)
    print(f"\n{'='*55}")
    print(f"  LEADGEN AGENCY API")
    print(f"{'='*55}")
    print(f"\n  Server: http://{args.host}:{args.port}")
    print(f"\n  Try:")
    print(f"    curl http://localhost:{args.port}/health")
    print(f"    curl http://localhost:{args.port}/campaigns")
    print(f"\n  Press Ctrl+C to stop\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Server stopped.")
        server.server_close()
