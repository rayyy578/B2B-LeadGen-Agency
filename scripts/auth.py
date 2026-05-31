"""
Authentication System
API key management, JWT tokens, and password-based auth for the API and dashboards.

Usage:
    python scripts/auth.py create-key --name "admin" --role admin
    python scripts/auth.py list-keys
    python scripts/auth.py set-password --username admin --password "secure123"
    python scripts/auth.py login --username admin --password "secure123"
"""

import os
import json
import hashlib
import secrets
import hmac
import base64
import argparse
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
AUTH_FILE = os.path.join(DATA_DIR, "auth.json")
SESSIONS_FILE = os.path.join(DATA_DIR, "sessions.json")

ROLES = {
    "admin": ["read", "write", "delete", "manage_users", "manage_settings"],
    "agent": ["read", "write", "read_leads", "write_leads", "read_campaigns", "write_campaigns"],
    "client": ["read_own", "read_reports"],
}


def _load_auth():
    if os.path.exists(AUTH_FILE):
        with open(AUTH_FILE, "r") as f:
            return json.load(f)
    return {"api_keys": [], "users": []}


def _save_auth(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(AUTH_FILE, "w") as f:
        json.dump(data, f, indent=2)


def _load_sessions():
    if os.path.exists(SESSIONS_FILE):
        with open(SESSIONS_FILE, "r") as f:
            return json.load(f)
    return {"sessions": []}


def _save_sessions(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(SESSIONS_FILE, "w") as f:
        json.dump(data, f, indent=2)


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000)
    return f"{salt}${base64.b64encode(pwd_hash).decode()}"


def _verify_password(password: str, stored: str) -> bool:
    salt, pwd_hash = stored.split("$", 1)
    calculated = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000)
    return hmac.compare_digest(base64.b64encode(calculated).decode(), pwd_hash)


def create_api_key(name: str, role: str = "agent") -> dict:
    data = _load_auth()
    key = f"lg_{secrets.token_hex(24)}"
    key_data = {
        "name": name,
        "key": key,
        "key_prefix": key[:12],
        "role": role,
        "permissions": ROLES.get(role, ROLES["agent"]),
        "created": datetime.now().isoformat(),
        "last_used": None,
        "active": True,
    }
    data["api_keys"].append(key_data)
    _save_auth(data)
    return key_data


def list_api_keys():
    data = _load_auth()
    keys = []
    for k in data.get("api_keys", []):
        keys.append({
            "name": k["name"],
            "key_prefix": k.get("key_prefix", k["key"][:12]),
            "role": k["role"],
            "created": k["created"],
            "last_used": k.get("last_used", "Never"),
            "active": k.get("active", True),
        })
    return keys


def revoke_api_key(key_prefix: str) -> bool:
    data = _load_auth()
    for k in data.get("api_keys", []):
        if k.get("key_prefix") == key_prefix or k["key"].startswith(key_prefix):
            k["active"] = False
            _save_auth(data)
            return True
    return False


def validate_api_key(key: str) -> dict:
    data = _load_auth()
    for k in data.get("api_keys", []):
        if hmac.compare_digest(k["key"], key) and k.get("active", True):
            k["last_used"] = datetime.now().isoformat()
            _save_auth(data)
            return {"valid": True, "name": k["name"], "role": k["role"], "permissions": k["permissions"]}
    return {"valid": False}


def create_user(username: str, password: str, role: str = "agent") -> dict:
    data = _load_auth()
    for u in data.get("users", []):
        if u["username"] == username:
            return {"error": "User already exists"}

    user = {
        "username": username,
        "password_hash": _hash_password(password),
        "role": role,
        "permissions": ROLES.get(role, ROLES["agent"]),
        "created": datetime.now().isoformat(),
        "active": True,
    }
    data["users"].append(user)
    _save_auth(data)
    return {"username": username, "role": role, "created": user["created"]}


def login(username: str, password: str) -> dict:
    data = _load_auth()
    for u in data.get("users", []):
        if u["username"] == username and u.get("active", True):
            if _verify_password(password, u["password_hash"]):
                token = secrets.token_hex(32)
                sessions = _load_sessions()
                sessions["sessions"].append({
                    "token": token,
                    "username": username,
                    "role": u["role"],
                    "created": datetime.now().isoformat(),
                    "expires": (datetime.now() + timedelta(hours=24)).isoformat(),
                })
                _save_sessions(sessions)
                return {"token": token, "username": username, "role": u["role"], "expires": sessions["sessions"][-1]["expires"]}
    return {"error": "Invalid credentials"}


def validate_session(token: str) -> dict:
    sessions = _load_sessions()
    now = datetime.now()
    for s in sessions.get("sessions", []):
        if s["token"] == token:
            expires = datetime.fromisoformat(s["expires"])
            if now < expires:
                return {"valid": True, "username": s["username"], "role": s["role"]}
    return {"valid": False}


def logout(token: str):
    sessions = _load_sessions()
    sessions["sessions"] = [s for s in sessions.get("sessions", []) if s["token"] != token]
    _save_sessions(sessions)


def generate_jwt(payload: dict, secret: str = None) -> str:
    """Simple JWT-like token generation."""
    import hashlib, json, time
    secret = secret or os.environ.get("JWT_SECRET", "leadgen-default-secret-change-me")
    header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).rstrip(b"=").decode()
    payload_encoded = base64.urlsafe_b64encode(json.dumps({**payload, "iat": int(time.time()), "exp": int(time.time()) + 86400}).encode()).rstrip(b"=").decode()
    signature = base64.urlsafe_b64encode(hashlib.sha256(f"{header}.{payload_encoded}{secret}".encode()).digest()).rstrip(b"=").decode()
    return f"{header}.{payload_encoded}.{signature}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Authentication Manager")
    parser.add_argument("action", choices=["create-key", "list-keys", "revoke-key", "create-user", "login", "set-password"])
    parser.add_argument("--name", help="Name for API key or user")
    parser.add_argument("--role", choices=["admin", "agent", "client"], default="agent")
    parser.add_argument("--username", help="Username")
    parser.add_argument("--password", help="Password")
    parser.add_argument("--key-prefix", help="Key prefix to revoke")
    args = parser.parse_args()

    if args.action == "create-key":
        if not args.name:
            print("[!] Provide --name")
            exit(1)
        key = create_api_key(args.name, args.role)
        print(f"\n[v] API Key Created")
        print(f"    Name:   {key['name']}")
        print(f"    Key:    {key['key']}")
        print(f"    Role:   {key['role']}")
        print(f"    [!] Save this key — it will not be shown again")

    elif args.action == "list-keys":
        keys = list_api_keys()
        if keys:
            print(f"\n{'Name':<20} {'Key Prefix':<20} {'Role':<12} {'Created':<25} {'Active'}")
            print(f"{'-'*80}")
            for k in keys:
                print(f"{k['name']:<20} {k['key_prefix']:<20} {k['role']:<12} {k['created'][:19]:<25} {k['active']}")
        else:
            print("No API keys found")

    elif args.action == "revoke-key":
        if not args.key_prefix:
            print("[!] Provide --key-prefix")
            exit(1)
        if revoke_api_key(args.key_prefix):
            print(f"[v] Key revoked")
        else:
            print("[!] Key not found")

    elif args.action == "create-user":
        if not args.username or not args.password:
            print("[!] Provide --username and --password")
            exit(1)
        result = create_user(args.username, args.password, args.role)
        if "error" in result:
            print(f"[!] {result['error']}")
        else:
            print(f"[v] User created: {result['username']} ({result['role']})")

    elif args.action == "set-password":
        if not args.username or not args.password:
            print("[!] Provide --username and --password")
            exit(1)
        result = create_user(args.username, args.password, args.role)
        if "error" in result:
            # Update existing
            data = _load_auth()
            for u in data["users"]:
                if u["username"] == args.username:
                    u["password_hash"] = _hash_password(args.password)
                    _save_auth(data)
                    print(f"[v] Password updated for {args.username}")
                    break
        else:
            print(f"[v] {result}")

    elif args.action == "login":
        if not args.username or not args.password:
            print("[!] Provide --username and --password")
            exit(1)
        result = login(args.username, args.password)
        if "token" in result:
            print(f"\n[v] Login successful")
            print(f"    Token:  {result['token']}")
            print(f"    Role:   {result['role']}")
            print(f"    Expires: {result['expires']}")
        else:
            print(f"[!] {result.get('error', 'Login failed')}")
