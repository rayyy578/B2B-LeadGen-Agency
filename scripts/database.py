"""
SQLite Database Layer
Migrates CSV data to SQLite for better querying, relationships, and performance.
All operations fall back to CSV if database is not initialized.

Usage:
    python scripts/database.py init                    # Create DB + migrate all CSVs
    python scripts/database.py migrate --client X      # Migrate single client
    python scripts/database.py query "SELECT * FROM leads WHERE score > 70"
    python scripts/database.py stats
"""

import os
import csv
import json
import sqlite3
import argparse
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "leadgen.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_connection()
    c = conn.cursor()

    c.executescript("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            tier TEXT DEFAULT 'growth',
            status TEXT DEFAULT 'active',
            lead_limit INTEGER DEFAULT 150,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER REFERENCES clients(id),
            first_name TEXT,
            last_name TEXT,
            title TEXT,
            company TEXT,
            email TEXT,
            phone TEXT,
            linkedin_url TEXT,
            score INTEGER DEFAULT 0,
            segment TEXT DEFAULT 'Cold',
            status TEXT DEFAULT 'new',
            source TEXT DEFAULT 'apollo',
            ml_score REAL,
            date_added TEXT DEFAULT (date('now')),
            date_updated TEXT DEFAULT (date('now'))
        );

        CREATE TABLE IF NOT EXISTS outreach_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER REFERENCES clients(id),
            lead_email TEXT,
            action TEXT NOT NULL,
            status TEXT DEFAULT 'done',
            notes TEXT,
            timestamp TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER REFERENCES clients(id),
            name TEXT,
            template_sequence TEXT,
            leads_count INTEGER DEFAULT 0,
            sent_count INTEGER DEFAULT 0,
            reply_count INTEGER DEFAULT 0,
            meeting_count INTEGER DEFAULT 0,
            status TEXT DEFAULT 'draft',
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER REFERENCES clients(id),
            type TEXT NOT NULL,
            title TEXT,
            message TEXT,
            read INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TEXT DEFAULT (datetime('now'))
        );

        CREATE INDEX IF NOT EXISTS idx_leads_client ON leads(client_id);
        CREATE INDEX IF NOT EXISTS idx_leads_email ON leads(email);
        CREATE INDEX IF NOT EXISTS idx_leads_segment ON leads(segment);
        CREATE INDEX IF NOT EXISTS idx_outreach_client ON outreach_log(client_id);
        CREATE INDEX IF NOT EXISTS idx_notifications_client ON notifications(client_id);
    """)

    conn.commit()
    conn.close()
    print(f"[v] Database initialized: {DB_PATH}")


def migrate_client(client_name: str):
    conn = get_connection()
    c = conn.cursor()

    safe = client_name.lower().replace(" ", "_").replace("'", "")

    # Upsert client
    campaigns_file = os.path.join(DATA_DIR, "campaigns.json")
    tier = "growth"
    if os.path.exists(campaigns_file):
        with open(campaigns_file, "r") as f:
            campaigns = json.load(f)
        camp = campaigns.get(client_name, {})
        tier = camp.get("tier", "growth")

    c.execute("INSERT OR IGNORE INTO clients (name, tier) VALUES (?, ?)", (client_name, tier))
    c.execute("SELECT id FROM clients WHERE name = ?", (client_name,))
    client_id = c.fetchone()["id"]

    # Migrate leads
    leads_file = os.path.join(DATA_DIR, f"{safe}_leads.csv")
    if os.path.exists(leads_file):
        count = 0
        with open(leads_file, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                c.execute("""
                    INSERT OR IGNORE INTO leads
                    (client_id, first_name, last_name, title, company, email, phone, linkedin_url, score, segment, status, date_added)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    client_id,
                    row.get("first_name", ""),
                    row.get("last_name", ""),
                    row.get("title", ""),
                    row.get("company", ""),
                    row.get("email", ""),
                    row.get("phone", ""),
                    row.get("linkedin_url", ""),
                    int(row.get("score", 0) or 0),
                    row.get("segment", "Cold"),
                    row.get("status", "new"),
                    row.get("date_added", datetime.now().strftime("%Y-%m-%d")),
                ))
                count += 1
        print(f"  [v] Migrated {count} leads for {client_name}")

    # Migrate outreach log
    outreach_file = os.path.join(DATA_DIR, f"{safe}_outreach_log.csv")
    if os.path.exists(outreach_file):
        count = 0
        with open(outreach_file, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                c.execute("""
                    INSERT INTO outreach_log (client_id, lead_email, action, status, notes, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    client_id,
                    row.get("email", ""),
                    row.get("action", ""),
                    row.get("status", "done"),
                    row.get("notes", ""),
                    row.get("date", datetime.now().isoformat()),
                ))
                count += 1
        print(f"  [v] Migrated {count} outreach log entries for {client_name}")

    conn.commit()
    conn.close()


def migrate_all():
    print(f"[*] Migrating all data to SQLite...")
    init_db()

    campaigns_file = os.path.join(DATA_DIR, "campaigns.json")
    if os.path.exists(campaigns_file):
        with open(campaigns_file, "r") as f:
            campaigns = json.load(f)
        for client_name in campaigns:
            migrate_client(client_name)
    else:
        # Try to find leads files
        for fname in os.listdir(DATA_DIR):
            if fname.endswith("_leads.csv"):
                client_name = fname.replace("_leads.csv", "").replace("_", " ").title()
                migrate_client(client_name)

    print(f"[v] Migration complete. DB: {DB_PATH}")


def query(sql: str, params: tuple = ()):
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute(sql, params)
        rows = c.fetchall()
        if sql.strip().upper().startswith("SELECT"):
            return [dict(r) for r in rows]
        else:
            conn.commit()
            return {"affected": c.rowcount}
    except Exception as e:
        return {"error": str(e)}
    finally:
        conn.close()


def stats():
    conn = get_connection()
    c = conn.cursor()

    stats_data = {}

    c.execute("SELECT COUNT(*) as c FROM clients")
    stats_data["clients"] = c.fetchone()["c"]

    c.execute("SELECT COUNT(*) as c FROM leads")
    stats_data["total_leads"] = c.fetchone()["c"]

    c.execute("SELECT segment, COUNT(*) as c FROM leads GROUP BY segment")
    stats_data["leads_by_segment"] = {r["segment"]: r["c"] for r in c.fetchall()}

    c.execute("SELECT COUNT(*) as c FROM outreach_log WHERE action = 'replied'")
    stats_data["total_replies"] = c.fetchone()["c"]

    c.execute("SELECT COUNT(*) as c FROM outreach_log WHERE action = 'meeting_booked'")
    stats_data["total_meetings"] = c.fetchone()["c"]

    c.execute("SELECT COUNT(*) as c FROM notifications WHERE read = 0")
    stats_data["unread_notifications"] = c.fetchone()["c"]

    c.execute("SELECT name, tier, status FROM clients")
    stats_data["client_list"] = [dict(r) for r in c.fetchall()]

    conn.close()
    return stats_data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SQLite Database Manager")
    parser.add_argument("action", choices=["init", "migrate", "query", "stats"], help="Action")
    parser.add_argument("--client", help="Client name for migration")
    parser.add_argument("--sql", help="SQL query to execute")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    if args.action == "init":
        init_db()
    elif args.action == "migrate":
        if args.client:
            migrate_client(args.client)
        else:
            migrate_all()
    elif args.action == "query":
        if not args.sql:
            print("[!] Provide --sql with query")
            exit(1)
        result = query(args.sql)
        if args.json:
            print(json.dumps(result, indent=2, default=str))
        else:
            if isinstance(result, list):
                print(f"\nResults ({len(result)} rows):")
                for r in result[:20]:
                    print(f"  {dict(r)}")
                if len(result) > 20:
                    print(f"  ... and {len(result) - 20} more")
            else:
                print(f"  {result}")
    elif args.action == "stats":
        s = stats()
        if args.json:
            print(json.dumps(s, indent=2, default=str))
        else:
            print(f"\n{'='*40}")
            print(f"  Database Statistics")
            print(f"{'='*40}")
            print(f"  Clients:           {s['clients']}")
            print(f"  Total Leads:       {s['total_leads']}")
            print(f"  Leads by Segment:  {s['leads_by_segment']}")
            print(f"  Total Replies:     {s['total_replies']}")
            print(f"  Total Meetings:    {s['total_meetings']}")
            print(f"  Unread Notifs:     {s['unread_notifications']}")
