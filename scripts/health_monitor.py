"""
System Health Monitor
Checks all system components and reports status. Run periodically for health checks.

Usage:
    python scripts/health_monitor.py
    python scripts/health_monitor.py --watch --interval 60
    python scripts/health_monitor.py --report
"""

import os
import json
import time
import socket
import argparse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
LOGS_DIR = os.path.join(BASE_DIR, "logs")


def check_disk_space() -> dict:
    import shutil
    usage = shutil.disk_usage(BASE_DIR)
    free_gb = usage.free / (1024 ** 3)
    total_gb = usage.total / (1024 ** 3)
    pct = usage.used / usage.total * 100
    status = "ok" if pct < 90 else "warning" if pct < 95 else "critical"
    return {"total_gb": round(total_gb, 1), "free_gb": round(free_gb, 1), "used_pct": round(pct, 1), "status": status}


def check_data_files() -> dict:
    checks = {}
    required_files = [
        ("campaigns.json", os.path.join(DATA_DIR, "campaigns.json")),
    ]
    for name, path in required_files:
        exists = os.path.exists(path)
        size = os.path.getsize(path) if exists else 0
        checks[name] = {"exists": exists, "size_kb": round(size / 1024, 1) if exists else 0}
    return checks


def check_directory_structure() -> dict:
    required_dirs = ["data", "scripts", "templates", "docs", "tools", "outreach", "dashboard", "api", "bots", "tests", "workflows"]
    results = {}
    for d in required_dirs:
        path = os.path.join(BASE_DIR, d)
        results[d] = {"exists": os.path.exists(path), "is_dir": os.path.isdir(path) if os.path.exists(path) else False}
    return results


def check_api_connectivity(port: int = 5000) -> dict:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        result = sock.connect_ex(("127.0.0.1", port))
        sock.close()
        return {"running": result == 0, "port": port}
    except Exception as e:
        return {"running": False, "error": str(e)}


def check_log_size() -> dict:
    log_file = os.path.join(LOGS_DIR, "leadgen.log")
    if os.path.exists(log_file):
        size_mb = os.path.getsize(log_file) / (1024 * 1024)
        return {"size_mb": round(size_mb, 2), "status": "ok" if size_mb < 50 else "warning"}
    return {"size_mb": 0, "status": "ok"}


def check_env_config() -> dict:
    env_file = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(env_file):
        return {"configured": False, "note": ".env file not found"}
    configured = []
    missing = []
    with open(env_file, "r") as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                key, _, val = line.partition("=")
                if val.strip():
                    configured.append(key.strip())
                else:
                    missing.append(key.strip())
    return {"configured": True, "keys_set": len(configured), "keys_missing": missing if missing else None}


def run_all_checks() -> dict:
    return {
        "timestamp": datetime.now().isoformat(),
        "hostname": socket.gethostname(),
        "python": __import__("sys").version,
        "disk": check_disk_space(),
        "directories": check_directory_structure(),
        "data_files": check_data_files(),
        "api": check_api_connectivity(),
        "logs": check_log_size(),
        "config": check_env_config(),
    }


def print_report(health: dict):
    status_icon = {"ok": "[v]", "warning": "[!]", "critical": "[X]"}
    status_color = {"ok": "PASS", "warning": "WARN", "critical": "FAIL"}

    print(f"\n{'='*55}")
    print(f"  SYSTEM HEALTH REPORT")
    print(f"  {health['timestamp'][:19]}")
    print(f"{'='*55}")

    print(f"\n  System:")
    print(f"    Host:   {health['hostname']}")
    print(f"    Python: {health['python']}")

    print(f"\n  Disk:")
    d = health["disk"]
    icon = status_icon.get(d["status"], "[?]")
    print(f"    {icon} {d['used_pct']}% used ({d['free_gb']} GB free / {d['total_gb']} GB total)")

    print(f"\n  API Server:")
    api = health["api"]
    if api["running"]:
        print(f"    [v] Running on port {api['port']}")
    else:
        print(f"    [!] Not running (start: python api/server.py)")

    print(f"\n  Data Files:")
    for name, info in health["data_files"].items():
        status = "[v]" if info["exists"] else "[ ]"
        size = f"({info['size_kb']} KB)" if info["exists"] else ""
        print(f"    {status} {name} {size}")

    print(f"\n  Directories ({len(health['directories'])} checked):")
    missing_dirs = [name for name, info in health["directories"].items() if not info["exists"]]
    if missing_dirs:
        print(f"    [!] Missing: {', '.join(missing_dirs)}")
    else:
        print(f"    [v] All present")

    print(f"\n  Logs:")
    log = health["logs"]
    print(f"    {'[v]' if log['status'] == 'ok' else '[!]'} {log['size_mb']} MB")

    print(f"\n  Configuration:")
    cfg = health["config"]
    if cfg["configured"]:
        print(f"    [v] .env found ({cfg['keys_set']} keys configured)")
        if cfg.get("keys_missing"):
            print(f"    [!] Missing values for: {', '.join(cfg['keys_missing'][:5])}")
    else:
        print(f"    [!] {cfg['note']}")

    overall = all(
        health["disk"]["status"] == "ok" and
        health["api"]["running"] and
        health["config"]["configured"]
    )
    print(f"\n  {'='*20} {'PASS' if overall else 'ISSUES DETECTED'} {'='*20}\n")

    return overall


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="System Health Monitor")
    parser.add_argument("--watch", action="store_true", help="Watch mode (poll every N seconds)")
    parser.add_argument("--interval", type=int, default=60, help="Poll interval in seconds")
    parser.add_argument("--report", action="store_true", help="Generate JSON report file")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    if args.watch:
        print(f"[*] Watching system health every {args.interval}s (Ctrl+C to stop)")
        try:
            while True:
                health = run_all_checks()
                os.system("cls" if os.name == "nt" else "clear")
                print_report(health)
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\n  Monitoring stopped.")
    else:
        health = run_all_checks()
        if args.json:
            print(json.dumps(health, indent=2))
        else:
            print_report(health)

        if args.report:
            report_path = os.path.join(DATA_DIR, f"health_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
            with open(report_path, "w") as f:
                json.dump(health, f, indent=2)
            print(f"  [v] Report saved: {report_path}")
