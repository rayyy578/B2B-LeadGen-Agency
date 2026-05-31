"""
Webhook Server for Real-Time Reply Capture
Listens for incoming webhooks from Instantly, SendGrid, or other email platforms.
Logs replies, bounces, and unsubscribes in real-time to the outreach log.

Usage:
    python scripts/webhook_server.py --port 8080
    python scripts/webhook_server.py --port 8080 --ngrok (auto exposes with ngrok)
"""

import os
import sys
import csv
import json
import argparse
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")


def get_client_from_email(email: str) -> str:
    campaigns_file = os.path.join(DATA_DIR, "campaigns.json")
    if not os.path.exists(campaigns_file):
        return None
    with open(campaigns_file, "r") as f:
        campaigns = json.load(f)
    for client, data in campaigns.items():
        leads_file = data.get("leads_file", "")
        if os.path.exists(leads_file):
            with open(leads_file, "r", encoding="utf-8") as lf:
                reader = csv.DictReader(lf)
                for row in reader:
                    if row.get("email", "").strip().lower() == email.lower():
                        return client
    return None


def log_event(client: str, email: str, action: str, details: str = ""):
    safe_name = client.lower().replace(" ", "_").replace("'", "")
    path = os.path.join(DATA_DIR, f"{safe_name}_outreach_log.csv")
    if not os.path.exists(path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["date", "email", "action", "status", "notes"])
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            email, action, "webhook", details,
        ])
    print(f"    [Logged] {action} \u2192 {email} for {client}")


class WebhookHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _respond(self, code: int, body: dict = None):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        if body:
            self.wfile.write(json.dumps(body).encode())

    def _parse_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode()
        content_type = self.headers.get("Content-Type", "")
        if "application/json" in content_type:
            return json.loads(raw)
        return parse_qs(raw)

    def do_POST(self):
        path = urlparse(self.path).path
        data = self._parse_body()
        print(f"\n[Webhook] POST {path} at {datetime.now().strftime('%H:%M:%S')}")

        if "/instantly/reply" in path:
            email = data.get("email", data.get("from_email", ""))
            client = data.get("client") or get_client_from_email(email)
            if client:
                log_event(client, email, "replied", json.dumps(data))
                self._respond(200, {"status": "logged", "action": "reply"})
            else:
                self._respond(200, {"status": "unknown_client", "email": email})

        elif "/instantly/bounce" in path:
            email = data.get("email", "")
            client = data.get("client") or get_client_from_email(email)
            if client:
                log_event(client, email, "bounced", json.dumps(data))
                self._respond(200, {"status": "logged", "action": "bounce"})
            else:
                self._respond(200, {"status": "unknown_client", "email": email})

        elif "/instantly/unsubscribe" in path:
            email = data.get("email", "")
            client = data.get("client") or get_client_from_email(email)
            if client:
                log_event(client, email, "unsubscribed", json.dumps(data))
                self._respond(200, {"status": "logged", "action": "unsubscribe"})
            else:
                self._respond(200, {"status": "unknown_client", "email": email})

        elif "/meeting-booked" in path:
            email = data.get("email", "")
            client = data.get("client") or get_client_from_email(email)
            if client:
                log_event(client, email, "meeting_booked", json.dumps(data))
                self._respond(200, {"status": "logged", "action": "meeting_booked"})
            else:
                self._respond(200, {"status": "unknown_client", "email": email})

        elif "/health" in path:
            self._respond(200, {"status": "ok", "time": datetime.now().isoformat()})

        else:
            print(f"    Unknown path: {path}")
            print(f"    Data: {json.dumps(data, indent=2)[:500]}")
            self._respond(200, {"status": "received", "note": "No handler for this path"})

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health" or path == "/":
            self._respond(200, {
                "service": "LeadGen Webhook Server",
                "status": "running",
                "time": datetime.now().isoformat(),
                "endpoints": [
                    "POST /instantly/reply",
                    "POST /instantly/bounce",
                    "POST /instantly/unsubscribe",
                    "POST /meeting-booked",
                    "GET /health",
                ],
                "setup": {
                    "instantly": "Settings > Webhooks > URL: http://your-server:PORT/instantly/reply",
                    "sendgrid": "Settings > Mail Settings > Event Webhook > URL: http://your-server:PORT/instantly/reply",
                },
            })
        else:
            self._respond(404, {"error": "Not found"})


def find_ngrok():
    import shutil
    return shutil.which("ngrok")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Webhook Server for Reply Capture")
    parser.add_argument("--port", type=int, default=8080, help="Port to listen on")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--ngrok", action="store_true", help="Auto-expose with ngrok")
    args = parser.parse_args()

    server = HTTPServer((args.host, args.port), WebhookHandler)

    print(f"\n{'='*55}")
    print(f"  WEBHOOK SERVER RUNNING")
    print(f"{'='*55}")
    print(f"\n  URL:      http://{args.host}:{args.port}")
    print(f"  Health:   http://{args.host}:{args.port}/health")
    print(f"\n  Endpoints:")
    print(f"    POST /instantly/reply")
    print(f"    POST /instantly/bounce")
    print(f"    POST /instantly/unsubscribe")
    print(f"    POST /meeting-booked")

    if args.ngrok:
        ngrok_path = find_ngrok()
        if ngrok_path:
            import subprocess
            print(f"\n  Starting ngrok on port {args.port}...")
            subprocess.Popen([ngrok_path, "http", str(args.port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print(f"  [v] ngrok started. Check http://localhost:4040 for URL.")
        else:
            print(f"\n  [!] ngrok not found. Install from https://ngrok.com")
            print(f"  Or expose manually with: ngrok http {args.port}")

    print(f"\n  Instantly webhook setup:")
    print(f"    Settings > Webhooks > Add:")
    print(f"    Reply:      http://YOUR_URL/instantly/reply")
    print(f"    Bounce:     http://YOUR_URL/instantly/bounce")
    print(f"    Unsubscribe: http://YOUR_URL/instantly/unsubscribe")
    print(f"\n{'='*55}\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print(f"\n  Server stopped.")
        server.server_close()
