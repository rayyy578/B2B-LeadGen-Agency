"""
Backup & Restore Utility
Saves all campaign data, configs, and scripts to a compressed archive.
Restores from a previous backup.

Usage:
    python scripts/backup.py backup --output leadgen_backup_20260531.zip
    python scripts/backup.py restore --input leadgen_backup_20260531.zip
    python scripts/backup.py list
"""

import os
import json
import zipfile
import argparse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
INVOICES_DIR = os.path.join(BASE_DIR, "invoices")

BACKUP_EXCLUDE = {
    "__pycache__", ".venv", "venv", "node_modules",
    ".git", ".vscode", ".idea",
}

BACKUP_INCLUDE_DIRS = [
    "data", "scripts", "templates", "docs", "tools",
    "workflows", "outreach", "dashboard", "api",
]

BACKUP_INCLUDE_FILES = [
    ".env.example", "README.md", "requirements.txt",
    "setup.py", "Dockerfile", "docker-compose.yml", ".gitignore",
]


def collect_files() -> list:
    files = []
    for dirname in BACKUP_INCLUDE_DIRS:
        dirpath = os.path.join(BASE_DIR, dirname)
        if not os.path.exists(dirpath):
            continue
        for root, dirs, filenames in os.walk(dirpath):
            dirs[:] = [d for d in dirs if d not in BACKUP_EXCLUDE]
            for fname in filenames:
                fpath = os.path.join(root, fname)
                if "__pycache__" not in fpath:
                    files.append(fpath)

    for fname in BACKUP_INCLUDE_FILES:
        fpath = os.path.join(BASE_DIR, fname)
        if os.path.exists(fpath):
            files.append(fpath)

    return files


def create_backup(output: str = None):
    if not output:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output = os.path.join(BASE_DIR, f"leadgen_backup_{ts}.zip")

    files = collect_files()
    if not files:
        print("[!] No files found to backup")
        return

    print(f"[*] Creating backup: {output}")
    print(f"    Files to backup: {len(files)}")

    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zipf:
        for fpath in files:
            arcname = os.path.relpath(fpath, BASE_DIR)
            zipf.write(fpath, arcname)

    size_mb = os.path.getsize(output) / (1024 * 1024)
    print(f"\n[v] Backup created: {output}")
    print(f"    Size: {size_mb:.2f} MB")
    print(f"    Files: {len(files)}")

    return output


def restore_backup(input_file: str):
    if not os.path.exists(input_file):
        print(f"[!] Backup not found: {input_file}")
        return

    print(f"[*] Restoring from: {input_file}")

    with zipfile.ZipFile(input_file, "r") as zipf:
        file_list = zipf.namelist()
        print(f"    Files to restore: {len(file_list)}")

        for fname in file_list:
            target = os.path.join(BASE_DIR, fname)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            zipf.extract(fname, BASE_DIR)

    print(f"\n[v] Restored {len(file_list)} files to {BASE_DIR}")
    print("    [!] Campaign data, configs, and scripts restored.")


def list_backups():
    backups = []
    for fname in os.listdir(BASE_DIR):
        if fname.startswith("leadgen_backup_") and fname.endswith(".zip"):
            fpath = os.path.join(BASE_DIR, fname)
            size = os.path.getsize(fpath) / (1024 * 1024)
            mtime = datetime.fromtimestamp(os.path.getmtime(fpath))
            backups.append((fname, size, mtime))

    if not backups:
        print("[!] No backups found in project directory")
        return

    print(f"\n{'='*55}")
    print(f"  AVAILABLE BACKUPS")
    print(f"{'='*55}")
    print(f"  {'Name':<45} {'Size':<10} {'Date'}")
    print(f"  {'-'*55}")
    for name, size, mtime in sorted(backups, reverse=True):
        print(f"  {name:<45} {size:<8.2f}MB {mtime.strftime('%Y-%m-%d %H:%M')}")
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Backup & Restore Utility")
    parser.add_argument("action", choices=["backup", "restore", "list"], help="Action to perform")
    parser.add_argument("--output", help="Output backup file path")
    parser.add_argument("--input", help="Input backup file path (for restore)")
    args = parser.parse_args()

    if args.action == "backup":
        create_backup(args.output)
    elif args.action == "restore":
        if not args.input:
            print("[!] Provide --input with the backup file path")
            exit(1)
        restore_backup(args.input)
    elif args.action == "list":
        list_backups()
