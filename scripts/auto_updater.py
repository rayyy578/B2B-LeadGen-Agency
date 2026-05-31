"""
Auto-Updater
Checks for new versions of LeadGen Agency and provides update instructions.

Usage:
    python scripts/auto_updater.py check
    python scripts/auto_updater.py check --json
    python scripts/auto_updater.py version
"""

import os
import json
import hashlib
import argparse
from datetime import datetime
from urllib.request import Request, urlopen

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION_FILE = os.path.join(BASE_DIR, "VERSION")

CURRENT_VERSION = "1.0.0"
REPO_URL = "https://api.github.com/repos/leadgen/leadgen-agency/releases/latest"
CHECKSUM_FILE = "checksums.txt"


def get_local_version() -> str:
    if os.path.exists(VERSION_FILE):
        with open(VERSION_FILE, "r") as f:
            return f.read().strip()
    return CURRENT_VERSION


def check_for_updates() -> dict:
    local_version = get_local_version()
    result = {
        "current_version": local_version,
        "latest_version": local_version,
        "update_available": False,
        "download_url": None,
        "release_notes": None,
        "checked_at": datetime.now().isoformat(),
    }

    try:
        req = Request(REPO_URL, headers={
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "LeadGen-Agency-Updater",
        })
        resp = urlopen(req, timeout=10)
        release = json.loads(resp.read().decode())

        latest = release.get("tag_name", "").lstrip("v")
        result["latest_version"] = latest
        result["download_url"] = release.get("zipball_url")
        result["release_notes"] = release.get("body", "")[:500] if release.get("body") else None

        if latest > local_version:
            result["update_available"] = True

    except Exception as e:
        result["error"] = str(e)

    return result


def compute_checksums() -> dict:
    """Compute SHA256 checksums for key files."""
    checksums = {}
    key_files = [
        "scripts/leadgen.py",
        "api/server.py",
        "scripts/config.py",
        "scripts/database.py",
        "scripts/auth.py",
        "setup.py",
        "pyproject.toml",
    ]

    for rel_path in key_files:
        full_path = os.path.join(BASE_DIR, rel_path)
        if os.path.exists(full_path):
            with open(full_path, "rb") as f:
                content = f.read()
                checksums[rel_path] = hashlib.sha256(content).hexdigest()

    return checksums


def verify_integrity() -> dict:
    """Verify file integrity against stored checksums."""
    expected_file = os.path.join(BASE_DIR, CHECKSUM_FILE)
    if not os.path.exists(expected_file):
        return {"verified": False, "note": "No checksums file found. Run with --checksum to create."}

    with open(expected_file, "r") as f:
        expected = {}
        for line in f:
            line = line.strip()
            if "  " in line:
                csum, path = line.split("  ", 1)
                expected[path] = csum

    current = compute_checksums()
    mismatches = []
    for path, expected_csum in expected.items():
        current_csum = current.get(path)
        if current_csum and current_csum != expected_csum:
            mismatches.append(path)

    return {
        "verified": len(mismatches) == 0,
        "mismatches": mismatches,
        "files_checked": len(expected),
    }


def print_update_info(info: dict):
    print(f"\n{'='*50}")
    print(f"  LEADGEN AGENCY — UPDATE CHECK")
    print(f"{'='*50}")
    print(f"  Current version:  v{info['current_version']}")
    print(f"  Latest version:   v{info['latest_version']}")

    if info["update_available"]:
        print(f"\n  [v] Update available!")
        print(f"  Download: {info.get('download_url', 'N/A')}")
        if info.get("release_notes"):
            print(f"\n  Release notes:")
            print(f"  {info['release_notes'][:300]}")
        print(f"\n  To update:")
        print(f"    1. Backup: python scripts/backup.py backup")
        print(f"    2. Download from GitHub")
        print(f"    3. Extract and replace files")
        print(f"    4. Run: python setup.py")
    else:
        if info.get("error"):
            print(f"\n  [!] Could not check: {info['error']}")
        else:
            print(f"\n  [v] You're up to date!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Auto-Updater")
    parser.add_argument("action", choices=["check", "version", "checksum", "verify"], help="Action")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    if args.action == "version":
        v = get_local_version()
        if args.json:
            print(json.dumps({"version": v}))
        else:
            print(f"LeadGen Agency v{v}")

    elif args.action == "check":
        info = check_for_updates()
        if args.json:
            print(json.dumps(info, indent=2))
        else:
            print_update_info(info)

    elif args.action == "checksum":
        checksums = compute_checksums()
        if args.json:
            print(json.dumps(checksums, indent=2))
        else:
            print(f"\nChecksums ({len(checksums)} files):")
            for path, csum in sorted(checksums.items()):
                print(f"  {csum}  {path}")

    elif args.action == "verify":
        result = verify_integrity()
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result["verified"]:
                print(f"\n[v] Integrity verified ({result['files_checked']} files)")
            else:
                print(f"\n[!] Integrity check FAILED")
                print(f"    Mismatched files: {result.get('mismatches', [])}")
