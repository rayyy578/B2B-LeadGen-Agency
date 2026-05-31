"""
API Middleware
Authentication, rate limiting, request logging, and error handling for the API server.
Patches into the LeadGenAPI handler class.

Usage:
    from middleware import apply_middleware
    apply_middleware(server)
"""

import os
import json
import time
import hmac
from datetime import datetime
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
AUTH_FILE = os.path.join(DATA_DIR, "auth.json")

RATE_LIMITS = {
    "default": {"requests": 100, "window": 60},
    "authenticated": {"requests": 500, "window": 60},
}

request_counts = defaultdict(list)


def check_rate_limit(ip: str, authenticated: bool = False) -> dict:
    limits = RATE_LIMITS["authenticated"] if authenticated else RATE_LIMITS["default"]
    now = time.time()
    window_start = now - limits["window"]

    request_counts[ip] = [t for t in request_counts[ip] if t > window_start]
    request_counts[ip].append(now)

    if len(request_counts[ip]) > limits["requests"]:
        return {"allowed": False, "retry_after": int(request_counts[ip][0] + limits["window"] - now)}
    return {"allowed": True}


def validate_auth_header(headers: dict) -> dict:
    auth = headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth[7:]

        # Check session token
        sessions_file = os.path.join(DATA_DIR, "sessions.json")
        if os.path.exists(sessions_file):
            with open(sessions_file, "r") as f:
                sessions = json.load(f)
            for s in sessions.get("sessions", []):
                if s["token"] == token:
                    expires = datetime.fromisoformat(s["expires"])
                    if datetime.now() < expires:
                        return {"authenticated": True, "method": "session", "username": s["username"], "role": s["role"]}

        # Check API key
        auth_file = AUTH_FILE
        if os.path.exists(auth_file):
            with open(auth_file, "r") as f:
                auth_data = json.load(f)
            for k in auth_data.get("api_keys", []):
                if hmac.compare_digest(k["key"], token) and k.get("active", True):
                    return {"authenticated": True, "method": "api_key", "name": k["name"], "role": k["role"]}

    return {"authenticated": False}


def check_permission(auth: dict, required_permission: str) -> bool:
    if not auth.get("authenticated"):
        return False
    if auth.get("role") == "admin":
        return True

    # Load permissions
    role = auth.get("role", "agent")
    from auth import ROLES
    perms = ROLES.get(role, ROLES["agent"])
    return required_permission in perms


def log_request(method: str, path: str, status: int, duration: float, auth: dict = None):
    log_path = os.path.join(BASE_DIR, "logs", "api_requests.log")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    user = auth.get("username") or auth.get("name", "anonymous") if auth else "anonymous"
    entry = {
        "timestamp": datetime.now().isoformat(),
        "method": method,
        "path": path,
        "status": status,
        "duration_ms": round(duration * 1000, 2),
        "user": user,
    }
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def apply_middleware(handler_class):
    """Decorate a BaseHTTPRequestHandler with auth, rate limiting, and logging."""
    original_route = handler_class._route

    def wrapped_route(self):
        ip = self.client_address[0]
        start = time.time()

        # Auth
        auth = validate_auth_header(self.headers)
        self.auth = auth

        # Rate limit
        rate = check_rate_limit(ip, auth.get("authenticated", False))
        if not rate["allowed"]:
            self.send_response(429)
            self.send_header("Content-Type", "application/json")
            self.send_header("Retry-After", str(rate["retry_after"]))
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Rate limit exceeded", "retry_after": rate["retry_after"]}).encode())
            log_request(self.command, self.path, 429, time.time() - start, auth)
            return

        # Route
        original_route(self)

        # Log
        duration = time.time() - start
        log_request(self.command, self.path, self._status_code if hasattr(self, '_status_code') else 200, duration, auth)

    handler_class._route = wrapped_route
    return handler_class
